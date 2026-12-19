"""Sidebar menus for the two dashboards (customer and professional)."""

CUSTOMER_NAV = ["Home", "Find land", "Design my building", "My projects",
                "Find professionals", "My budget", "Messages", "My account",
                "BEDROCK Supply"]

PRO_NAV = ["Professional overview", "Project management", "BEDROCK Architect", "BEDROCK Land",
           "Quotations & tenders", "BEDROCK Site", "BEDROCK Proof", "BEDROCK Supply",
           "BEDROCK Finance", "BEDROCK Network", "Business profile"]

# Menu items each profession sees first.
PRIORITY = {
    "architect": ["BEDROCK Architect", "Quotations & tenders", "Project management"],
    "builder": ["Project management", "Quotations & tenders", "BEDROCK Site", "BEDROCK Supply", "BEDROCK Finance"],
    "agent": ["BEDROCK Land", "Quotations & tenders", "Business profile"],
    "quantity_surveyor": ["BEDROCK Finance", "Quotations & tenders", "BEDROCK Supply"],
    "engineer": ["Project management", "BEDROCK Proof", "BEDROCK Architect"],
    "developer": ["Project management", "BEDROCK Land", "BEDROCK Finance"],
    "project_manager": ["Project management", "BEDROCK Site", "BEDROCK Proof"],
    "supplier": ["BEDROCK Supply", "Quotations & tenders", "Business profile"],
    "interior_designer": ["BEDROCK Architect", "BEDROCK Supply", "Quotations & tenders", "Business profile"],
    "other_professional": ["Quotations & tenders", "Project management", "Business profile"],
}
