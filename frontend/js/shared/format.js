/** 12345.6 -> "$12,346" */
export const formatUsd = (value) => "$" + Math.round(value).toLocaleString("en-US");
