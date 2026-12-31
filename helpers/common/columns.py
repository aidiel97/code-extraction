#every dataset is converted to these columns before the extraction
datasetColumns = [
  'cve_id', 'vulnerability_type', 'language', 'file', 'method', 'vulnerable_code',
  'fixed_code', 'commit_hash', 'repo', 'commit_msg', 'granularity',
]

#possible column names in the dataset, the first match is used
aliasDict = {
  'vulnerableCode': ['vulnerable_code', 'func_before', 'code_before', 'before', 'buggy_code', 'flawed_code', 'old_code', 'vul_code'],
  'fixedCode': ['fixed_code', 'func_after', 'code_after', 'after', 'patched_code', 'repaired_code', 'new_code', 'patch_code'],
  'code': ['code', 'code_snippet', 'snippet', 'source_code', 'func', 'function', 'statement', 'raw_code', 'content'],
  'link': ['link', 'url', 'github_link', 'github_url', 'advisory_url', 'commit_url', 'commit_link', 'reference'],
  'safety': ['safety', 'label', 'target', 'is_vulnerable', 'vulnerable', 'status', 'class', 'verdict'],
  'severity': ['severity', 'cvss_severity', 'risk', 'priority'],
  'language': ['language', 'lang', 'programming_language', 'file_extension', 'extension', 'ext', 'ecosystem'],
  'cve': ['cve_id', 'cve', 'ghsa_id', 'advisory_id', 'id'],
  'file': ['file', 'file_path', 'file_name', 'filename', 'filepath', 'file_paths', 'location'],
  'method': ['method', 'function_name', 'func_name', 'symbol'],
  'repo': ['repo', 'repository', 'repo_url', 'project', 'package'],
  'message': ['commit_msg', 'commit_message', 'title', 'message', 'description'],
  'commitHash': ['commit_hash', 'hash', 'sha', 'commit', 'commit_id', 'commit_sha', 'fix_commit', 'fixing_commit'],
  'vulnerabilityType': ['vulnerability_type', 'vuln_type', 'category', 'attack_type', 'flaw_type'],
}

#dangerous behaviour of a statement
sinkColumns = [
  'is_process_exec', 'is_db_query', 'is_dynamic_eval', 'is_deserialization', 'is_file_io',
  'is_network_call', 'is_output_render', 'uses_string_concat_or_format',
]

#calculated from the code only, so all of them can be used as the input of a model
featureColumns = [
  'language',
  #structure
  'statement_type', 'parent_block_type', 'nesting_depth', 'num_source_lines', 'token_count', 'char_length',
  'is_compound', 'num_direct_children', 'cyclomatic_contribution',
  #call and sink
  'num_calls', 'top_level_call_name', 'call_target_kind', 'is_process_exec', 'is_db_query',
  'is_dynamic_eval', 'is_deserialization', 'is_file_io', 'is_dynamic_include', 'is_network_call',
  'is_output_render', 'uses_string_concat_or_format',
  #expression and variable
  'num_variables_defined', 'num_variables_used', 'uses_only_literals', 'num_arguments', 'num_operators',
  'num_string_literals', 'num_number_literals',
  #guard
  'guard_count', 'inside_error_handler', 'is_error_handling_statement', 'sanitization_call_detected',
  #position and neighbor
  'has_previous_statement', 'has_next_statement', 'num_statements_before', 'num_statements_after',
  'relative_position', 'parent_statement_type', 'previous_statement_type', 'next_statement_type',
  'num_siblings', 'num_descendants',
  #relation with other statements in the function
  'num_prior_uses', 'num_later_uses', 'num_prior_checks', 'uses_parameter',
  #function
  'is_top_level', 'function_num_statements', 'function_num_parameters',
]

#extraction folder, the first four columns are only for joining, splitting, and filtering
featureFileColumns = ['statement_id', 'pair_id', 'has_fix', 'parse_status']+featureColumns+['label']

#info folder, must not be used as the input of a model because some columns reveal the label
infoFileColumns = [
  'statement_id', 'parent_statement_id', 'code_id', 'pair_id', 'origin', 'function_name', 'line_start', 'line_end',
  'fixed_line_start', 'fixed_line_end', 'raw_text', 'text_hash', 'vulnerability_type', 'label', 'label_source',
]

#codes folder, one row for each code
codeFileColumns = [
  'code_id', 'pair_id', 'dataset', 'version', 'has_fix', 'language', 'cve_id', 'vulnerability_type',
  'commit_hash', 'repo', 'file_path', 'method', 'parse_status', 'num_statements', 'code',
]
