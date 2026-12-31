import interfaces.cli.main as cli
import interfaces.cli.dataset as datasetMenu
import pkg.feature.domain as feature
import pkg.source.domain as source

if __name__ == "__main__":
  listMenu = [
    ('Extract features from one dataset', lambda: feature.extractSource(datasetMenu.getDataset(source.getSources()))),
    ('Extract features from all datasets', feature.extractAllSources),
  ]
  cli.menu(listMenu)
