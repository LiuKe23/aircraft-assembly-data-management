# v0.2 Demo Database Snapshot

This folder stores the database version material for the `web-platform-api-integration` v0.2 demo state.

## Included

- `mysql_data_integration_demo.sql`: exported MySQL `data_integration_demo` schema and data.
- `neo4j_demo_graph.cypher`: exported Neo4j demo ontology/mapping/instance graph.
- `minio_manifest.json`: exported MinIO object pointer and metadata manifest.
- `minio_objects/`: mirrored MinIO object bytes for the exported buckets.
- `minio_objects_index.json`: mapping from `bucket/object_key` to local mirrored files.
- `export_neo4j_snapshot.py`: script to export the current Neo4j demo graph to `neo4j_demo_graph.cypher`.
- `export_minio_manifest.py`: script to export the MinIO object manifest to `minio_manifest.json`.
- `export_minio_objects.py`: script to mirror MinIO object bytes to `minio_objects/`.
- `restore_minio_objects.py`: script to restore mirrored objects back into MinIO.

## Current Export Status

MySQL, Neo4j, MinIO metadata, and MinIO object bytes were exported successfully after the local SSH tunnels were available:

- Neo4j Bolt: `localhost:7693`
- MinIO API: `localhost:9000`

To refresh the Neo4j and MinIO snapshots, run:

```powershell
cd "C:\Users\LIUKE\Documents\New project 3"
python web-platform/db_snapshots/v0.2_demo/export_neo4j_snapshot.py
python web-platform/db_snapshots/v0.2_demo/export_minio_manifest.py
python web-platform/db_snapshots/v0.2_demo/export_minio_objects.py
```

## Restore MySQL

```powershell
$env:MYSQL_PWD="123456"
mysql -h 127.0.0.1 -P 3306 -u root --default-character-set=utf8mb4 < web-platform/db_snapshots/v0.2_demo/mysql_data_integration_demo.sql
Remove-Item Env:MYSQL_PWD
```

## Restore Neo4j

Open Neo4j Browser or cypher-shell against the demo database and run:

```cypher
:source web-platform/db_snapshots/v0.2_demo/neo4j_demo_graph.cypher
```

The export script writes a first statement that clears the exported demo labels before recreating nodes and relationships.

## Restore MinIO

`minio_objects/` contains the mirrored object bytes. Restore them with:

```powershell
python web-platform/db_snapshots/v0.2_demo/restore_minio_objects.py
```

The restore script recreates missing buckets and uploads every object to its original `bucket/object_key`.
