import { $ } from "../shared/dom.js";

const DUE_DILIGENCE = [
  "Title deed checked by a registered legal practitioner",
  "Seller identity and authority to sell",
  "Survey diagram and boundary beacons",
  "Local authority planning permission",
  "Zoning and permitted land use",
  "Outstanding rates or other charges",
  "Servicing status (water, power, sewer)",
  "Road access and servitudes",
  "Environmental restrictions and flood risk",
  "Independent legal review of the sale agreement",
];

export function renderChecklist() {
  $("#ddl").innerHTML = DUE_DILIGENCE.map((item) => "<li>" + item + "</li>").join("");
}
