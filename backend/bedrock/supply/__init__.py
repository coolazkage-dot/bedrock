"""BEDROCK SUPPLY: product intelligence, supplier marketplace and cost intelligence.

Modules:
  constants.py        fixed lists: categories, units, states
  models.py           database tables for the supply marketplace
  schemas.py          request bodies
  suppliers.py        supplier profiles and verification
  products.py         product records, search, filters, alternatives, comparison
  inventory.py        stock and availability records
  pricing.py          price labels, staleness warnings, currency conversion, totals
  ingestion.py        CSV catalogue upload and data source registry
  cost_intelligence.py quantity assumptions, waste, subtotals, total costs
  project_materials.py project materials list, shopping list, report export
  quotations.py       supplier quotation requests and real supplier responses
  intelligence.py     question understanding and product recommendations for AI answers
  substitutions.py    material substitution rules with trade-offs
  seed_demo.py        clearly labelled demonstration catalogue (admin only)
  routes_*.py         documented API endpoints
"""
