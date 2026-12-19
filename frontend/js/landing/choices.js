// The two "what would you like to do first?" sheets opened by the hero buttons.
// Each option: [title, subtitle, background theme, message, link]

// Where "Open the demo" leads. These are the published demos; when you host this project
// yourself, point them at "index.html" (Architect and Land) and "dashboards.html".
export const ARCHITECT_URL = "https://claude.ai/artifact/EhqAqkkX2ao6c5UZcoNbfq";
export const DASHBOARDS_URL = "https://claude.ai/artifact/MbFKpyX4UN9bYm24YQTByb";

export const SHEETS = {
  home: {
    title: "Explore BEDROCK",
    subtitle: "What would you like to do first?",
    options: [
      [
        "Find land",
        "Search plots on the map of Zimbabwe",
        "land",
        "The Land tab in the design studio has the map and filters.",
        ARCHITECT_URL,
      ],
      [
        "Design my building",
        "Describe it and get three concepts",
        "arch",
        "This opens the design studio.",
        ARCHITECT_URL,
      ],
      [
        "Find professionals",
        "Architects, builders and engineers",
        "home",
        "The customer dashboard demo lets you request quotations.",
        DASHBOARDS_URL,
      ],
    ],
  },
  pro: {
    title: "Enter the professional workspace",
    subtitle: "Choose how you work. Your menu is arranged to match.",
    options: [
      ["Architect", "Briefs, 3D models and floor plans", "arch", "The design studio is your main tool.", ARCHITECT_URL],
      [
        "Builder or contractor",
        "Quotations, site work and milestones",
        "pro",
        "The professional dashboard demo shows incoming quotation requests.",
        DASHBOARDS_URL,
      ],
      [
        "Estate agent",
        "Listings and enquiries",
        "land",
        "Agent listing screens are not built yet. The Land tab shows the demo listings.",
        ARCHITECT_URL,
      ],
      [
        "Quantity surveyor",
        "Costs and quantities",
        "pro",
        "Bills of quantities are not built yet. The dashboard demo shows quotations.",
        DASHBOARDS_URL,
      ],
    ],
  },
};
