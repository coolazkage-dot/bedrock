"""Routers for BEDROCK SUPPLY, product intelligence, project materials, enquiries and supplier quotations."""
from ..supply.routes_catalogue import router as catalogue
from ..supply.routes_engagement import router as engagement
from ..supply.routes_intelligence import router as intelligence
from ..supply.routes_projects import router as projects

routers = (catalogue, projects, intelligence, engagement)
