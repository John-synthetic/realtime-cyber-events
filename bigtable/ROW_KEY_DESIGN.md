# Bigtable row-key design

## Online access pattern

The online inference service needs the latest state for a known user and feature family.

Recommended row key:

```text
user#{reversed_user_hash}#feature#{feature_family}
```

Example:

```text
user#8f31c2#feature#engagement
```

## Why the hash prefix exists

A monotonically increasing user ID can create tablet hotspots. A stable hash prefix spreads writes while preserving deterministic point lookup.

## Column families

- `v`: current feature values
- `m`: metadata such as source event time, computation version, and freshness
- `q`: quality flags

Historical analytical features remain in BigQuery. Bigtable holds only the online-serving representation.
