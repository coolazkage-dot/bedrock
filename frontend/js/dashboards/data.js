// Demo data for the dashboards page. In the real system these come from the backend
// (see backend/bedrock/navigation.py and roles.py); keep the two in step.

export const CUSTOMER_NAV = [
  "Home",
  "Find land",
  "Design my building",
  "My projects",
  "Find professionals",
  "My budget",
  "Messages",
  "My account",
];

export const PRO_NAV = [
  "Professional overview",
  "Project management",
  "BEDROCK Architect",
  "BEDROCK Land",
  "Quotations & tenders",
  "BEDROCK Site",
  "BEDROCK Proof",
  "BEDROCK Supply",
  "BEDROCK Finance",
  "BEDROCK Network",
  "Business profile",
];

// Menu items each profession sees first.
export const PRIORITY = {
  architect: ["BEDROCK Architect", "Quotations & tenders", "Project management"],
  builder: ["Project management", "Quotations & tenders", "BEDROCK Site", "BEDROCK Supply", "BEDROCK Finance"],
  agent: ["BEDROCK Land", "Quotations & tenders", "Business profile"],
  quantity_surveyor: ["BEDROCK Finance", "Quotations & tenders", "BEDROCK Supply"],
  engineer: ["Project management", "BEDROCK Proof", "BEDROCK Architect"],
  developer: ["Project management", "BEDROCK Land", "BEDROCK Finance"],
  project_manager: ["Project management", "BEDROCK Site", "BEDROCK Proof"],
  supplier: ["BEDROCK Supply", "Quotations & tenders", "Business profile"],
};

export { CATEGORY_LABEL } from "../shared/categories.js";

export const VERIFICATION_LABELS = [
  "Identity verified",
  "Business verified",
  "Qualifications verified",
  "Professional registration verified",
  "Portfolio reviewed",
];

// `cats` = professional categories; `both` = has a customer workspace as well.
export const DEMO_USERS = {
  cust: { name: "Customer demo", cats: [] },
  build: { name: "Builder demo", cats: ["builder"] },
  arch: { name: "Architect demo", cats: ["architect"] },
  agent: { name: "Estate agent demo", cats: ["agent"] },
  both: { name: "Customer + architect demo", cats: ["architect"], both: true },
};
