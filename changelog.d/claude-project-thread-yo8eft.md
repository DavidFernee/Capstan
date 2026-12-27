- The runtime unit test for the collector's verify mode under stress works out how much it must free
  before a forced collection checks the quarantine again, instead of freeing a fixed 6.4 MB. When an
  earlier test had left several megabytes of garbage the fixed amount was too little, and the test
  failed by chance.
