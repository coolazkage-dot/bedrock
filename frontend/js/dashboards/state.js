// Everything the demo remembers. It lives in this page only and is lost on reload.
export const state = {
  user: null, // one of DEMO_USERS
  workspace: "customer", // "customer" | "professional"
  view: "", // the selected menu item
  enquiries: [], // { id, cat, msg, q: [quotes] }
  nextEnquiryId: 1,
};
