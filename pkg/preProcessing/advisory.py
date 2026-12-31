import json
import re
import urllib.request

from helpers.common.globalConfig import FETCH_GITHUB, GITHUB_TOKEN
from pkg.preProcessing.diff import splitDiff

API_URL = 'https://api.github.com/'
MAX_REQUEST = 25
TIMEOUT = 2.5

commitPattern = re.compile(r'github\.com/([^/]+/[^/]+)/commit/([0-9a-f]{7,40})', re.IGNORECASE)
advisoryPattern = re.compile(r'GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}', re.IGNORECASE)

#status of the requests in one dataset, isActive is False after the first failure
def createSession():
  return {'isActive': FETCH_GITHUB, 'total': 0, 'resultDict': {}}

def requestJson(url):
  headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'code-extraction'}
  if GITHUB_TOKEN:
    headers['Authorization'] = 'Bearer '+GITHUB_TOKEN
  with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as response:
    return json.loads(response.read().decode('utf-8', errors='replace'))

def getCommit(link):
  commit = commitPattern.search(link)
  if commit:
    return commit

  advisory = advisoryPattern.search(link)
  if advisory is None:
    return None
  for reference in requestJson(API_URL+'advisories/'+advisory.group(0)).get('references') or []:
    url = reference if isinstance(reference, str) else reference.get('url') or ''
    commit = commitPattern.search(url)
    if commit:
      return commit
  return None

#return (vulnerable code, fixed code, commit hash) of the first changed file, or None
def fetchCommitDiff(link, session):
  link = link.strip()
  if link in session['resultDict']:
    return session['resultDict'][link]
  if not session['isActive'] or link == '' or session['total'] >= MAX_REQUEST:
    return None

  try:
    session['total'] += 1
    commit = getCommit(link)
    if commit is None:
      return None

    data = requestJson(API_URL+'repos/'+commit.group(1)+'/commits/'+commit.group(2))
    for changedFile in data.get('files') or []:
      vulnerableCode, fixedCode = splitDiff(changedFile.get('patch') or '')
      if vulnerableCode and fixedCode:
        session['resultDict'][link] = (vulnerableCode, fixedCode, data.get('sha') or '')
        return session['resultDict'][link]
  except (OSError, ValueError):
    #offline or limited, so the next rows do not wait for the timeout
    session['isActive'] = False
    print('GitHub cannot be accessed, the remaining advisories are skipped')
  return None
