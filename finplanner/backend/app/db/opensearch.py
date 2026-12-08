from opensearchpy import OpenSearch

from app.core.config import OPENSEARCH_HOST

client = OpenSearch(hosts=[OPENSEARCH_HOST])