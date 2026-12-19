// Local development uses localhost. Hosted builds use the BEDROCK Render API.
// Change the production URL if you deploy the API under a custom domain.
(() => {
  const host = window.location.hostname;
  const local = host === "localhost" || host === "127.0.0.1";
  window.BEDROCK = {
    API_BASE: local ? "http://localhost:8000" : "https://bedrock-api.onrender.com",
    GOOGLE_MAPS_API_KEY: ""
  };
})();
