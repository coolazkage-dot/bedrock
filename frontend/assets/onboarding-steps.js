/* The onboarding questions. EDIT THIS FILE to change, add or remove questions.
   Field types: text, textarea, number, select (options), chips (many options; saved as a list). `opts.X` means a list loaded from the backend. */
window.OnboardingSteps = {
  customer: [
    { title: "What are you planning?", lead: "A few words is enough. You can change everything later.", fields: [
      { id: "planning", type: "textarea", label: "What are you planning?", placeholder: "For example: a 3-bedroom family home in Marondera" },
      { id: "intent", type: "select", label: "Are you building, buying, selling, renting or renovating?", options: ["Building", "Buying", "Selling", "Renting", "Renovating", "Not sure yet"] } ] },
    { title: "Where and how much?", lead: "This helps BEDROCK show relevant land and professionals. Amounts are in US dollars.", fields: [
      { id: "province", type: "select", label: "Where is your project located? (province)", options: "provinces" },
      { id: "town", type: "text", label: "Town or area", placeholder: "For example: Marondera" },
      { id: "budget", type: "select", label: "Estimated budget (USD)", options: ["Under $10,000", "$10,000 to $30,000", "$30,000 to $60,000", "$60,000 to $100,000", "$100,000 to $250,000", "Over $250,000", "Not sure yet"] },
      { id: "owns_land", type: "select", label: "Do you already own land?", options: ["Yes, I own land", "No, I need land", "I am still looking", "Not applicable"] } ] },
    { title: "What kind of property interests you?", lead: "Choose any that apply.", fields: [
      { id: "property_types", type: "chips", label: "Property types", options: ["House", "Townhouse or cluster", "Apartment or flat", "Residential stand", "Commercial building", "Farm or agricultural land", "Holiday home", "Other"] } ] } ],
  professional: [
    { title: "What do you offer, and where?", lead: "Choose all that apply. Clients can filter by these.", fields: [
      { id: "services", type: "chips", label: "Services you offer", options: "services" },
      { id: "service_areas", type: "chips", label: "Where do you operate?", options: "provinces" } ] },
    { title: "Experience and qualifications", lead: "Everything here is shown as submitted by you. BEDROCK checks credentials separately, and nothing is marked verified automatically.", fields: [
      { id: "experience_years", type: "number", label: "Years of experience", min: 0, max: 70 },
      { id: "q_title", type: "text", label: "Highest relevant qualification", placeholder: "For example: BSc Civil Engineering" },
      { id: "q_institution", type: "text", label: "Institution" }, { id: "q_year", type: "number", label: "Year awarded", min: 1950, max: 2100 },
      { id: "registration_body", type: "text", label: "Professional registration body (if any)", placeholder: "For example: Zimbabwe Institute of Architects" },
      { id: "registration_number", type: "text", label: "Registration number (if any)" } ] },
    { title: "Portfolio and availability", lead: "You can upload portfolio pictures later from your profile.", fields: [
      { id: "business_name", type: "text", label: "Business name (optional)" },
      { id: "portfolio_url", type: "text", label: "Portfolio or website link (optional)", placeholder: "https://" },
      { id: "availability", type: "select", label: "Are you currently accepting projects?", options: [{ value: "accepting", label: "Yes, accepting projects" }, { value: "limited", label: "Limited availability" }, { value: "not_accepting", label: "Not at the moment" }] } ] } ]
};
