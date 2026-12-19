// "Add a listing as a seller or agent". Held in this page only: nothing is saved or sent.
import { $ } from "../shared/dom.js";
import { findTown } from "../shared/towns.js";
import { landState } from "./store.js";

export function initSellerForm(onAdded) {
  $("#sadd").onclick = () => {
    const title = $("#sf-ti").value.trim();
    const price = +$("#sf-p").value;
    const size = +$("#sf-z").value;
    const contact = $("#sf-co").value.trim();
    const message = $("#smsg");

    if (title.length < 3 || !(price > 0) || !(size > 0) || contact.length < 3) {
      message.textContent = "Please give a title, a price above 0, a size above 0 and a contact.";
      return;
    }

    const town = findTown($("#sf-t").value);
    landState.listings.unshift({
      id: "u" + Date.now(),
      title,
      town: town.name,
      cat: $("#sf-c").value,
      svc: $("#sf-s").checked,
      price,
      size,
      lat: town.lat,
      lon: town.lon,
      demo: false,
      contact,
    });
    message.textContent =
      "Added for this session only. It is marked unverified and is not saved or shown to anyone else.";
    onAdded();
  };
}
