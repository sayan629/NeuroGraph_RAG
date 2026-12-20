import json, os
from pathlib import Path
import httpx
from neo4j import GraphDatabase
from sqlalchemy import create_engine, text

result=json.loads(Path(r"D:\NeuroGraph-RAG\reports\phase_9_5_isolated\integration_results.json").read_text(encoding="utf-8"))
db=create_engine(os.environ["DATABASE_URL"])
with db.connect() as c:
    snapshot=c.execute(text("select snapshot_revision from dataset_import_jobs")).scalar_one()
    pg={"version":c.execute(text("select version()")).scalar_one().split(",")[0],
        "job_status":c.execute(text("select status from dataset_import_jobs")).scalar_one(),
        "published_at":str(c.execute(text("select published_at from corpus_snapshots where snapshot_revision=:s"),{"s":snapshot}).scalar_one()),
        "jobs":c.execute(text("select count(*) from dataset_import_jobs")).scalar_one(),
        "paragraph_map":c.execute(text("select count(*) from dataset_paragraph_map")).scalar_one(),
        "documents_withdrawn":c.execute(text("select count(*) from documents where withdrawn_at is not null")).scalar_one(),
        "revisions_retained":c.execute(text("select count(*) from document_revisions where snapshot_revision=:s"),{"s":snapshot}).scalar_one(),
        "chunks_retained":c.execute(text("select count(*) from document_chunks where snapshot_revision=:s"),{"s":snapshot}).scalar_one(),
        "graph_outbox_total":c.execute(text("select count(*) from graph_projection_outbox")).scalar_one(),
        "graph_outbox_completed":c.execute(text("select count(*) from graph_projection_outbox where completed_at is not null")).scalar_one(),
        "graph_outbox_pending":c.execute(text("select count(*) from graph_projection_outbox where completed_at is null")).scalar_one()}
client=httpx.Client(base_url=os.environ["QDRANT_URL"],headers={"api-key":os.environ["QDRANT_API_KEY"]},timeout=20)
collections=client.get("/collections").json()["result"]["collections"]
qdrant={"collections":[x["name"] for x in collections]}
for x in collections:
    info=client.get(f"/collections/{x['name']}").json()["result"]
    qdrant["vector_dimension"]=info["config"]["params"]["vectors"]["size"]
    qdrant["distance"]=info["config"]["params"]["vectors"]["distance"]
    qdrant["count_after_withdrawal"]=client.post(f"/collections/{x['name']}/points/count",json={"exact":True}).json()["result"]["count"]
client.close()
driver=GraphDatabase.driver(os.environ["NEO4J_URI"],auth=("neo4j",os.environ["NEO4J_PASSWORD"]))
with driver.session() as session:
    row=session.run("CALL dbms.components() YIELD versions RETURN versions[0] AS version").single()
    counts=session.run("MATCH (n) RETURN count(n) AS nodes").single()
    neo4j={"version":row["version"],"nodes_after_withdrawal":counts["nodes"]}
driver.close();db.dispose()
print(json.dumps({"postgres":pg,"qdrant":qdrant,"neo4j":neo4j},indent=2,sort_keys=True))
