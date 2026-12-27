# Version 32

### Origin: Version_31

Changes: 
- Made q25_ml and q75_ml mandatory columns (removed all fallback approximations)
- Unified DataFrame extraction between evaluate_drink() and find_best_additions()
- Vectorized context-aware pour realism (_drink_pour_realism)
- Removed redundant CatalogCache state, legacy filename lists, and no-op constants