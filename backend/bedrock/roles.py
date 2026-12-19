"""Account roles, professional categories and verification steps."""

# Roles stored on User.role. Administrators are never self-registered.
ROLES = ("homeowner", "architect", "engineer", "quantity_surveyor", "contractor",
         "supplier", "project_manager", "agent", "interior_designer",
         "other_professional", "administrator")
SELF_SERVE_ROLES = ROLES[:-1]

# Categories a professional can sign up under (stored on ProRole.category).
PRO_CATS = ("builder", "architect", "engineer", "quantity_surveyor",
            "agent", "developer", "project_manager", "supplier",
            "interior_designer", "other_professional")

CAT_TO_ROLE = {
    "builder": "contractor",
    "architect": "architect",
    "engineer": "engineer",
    "quantity_surveyor": "quantity_surveyor",
    "agent": "agent",
    "developer": "homeowner",
    "project_manager": "project_manager",
    "supplier": "supplier",
    "interior_designer": "interior_designer",
    "other_professional": "other_professional",
}
ROLE_TO_CAT = {
    "contractor": "builder",
    "architect": "architect",
    "engineer": "engineer",
    "quantity_surveyor": "quantity_surveyor",
    "agent": "agent",
    "project_manager": "project_manager",
    "supplier": "supplier",
    "interior_designer": "interior_designer",
    "other_professional": "other_professional",
}

# Steps only an administrator can mark as done, after checking real evidence.
VERIFICATION_STEPS = ("identity", "business", "qualifications", "registration", "portfolio")
