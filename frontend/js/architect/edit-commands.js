// "Edit the selected concept": plain-text commands such as "add a bedroom" or "remove the pool".
// Keyword matching only, not an AI model.
import { stackedLayout } from "./layouts.js";
import { currentDesign, state } from "./state.js";

const ROOF_TYPES = ["flat", "mono", "gable"];

/** Apply one command to the selected design. Returns the message to show the user. */
export function applyEditCommand(command) {
  const text = command.toLowerCase();
  const design = currentDesign();
  const brief = design.brief;
  const turnsOff = /remove|no |without/.test(text);

  // Any command that changes the room programme regenerates the template layout,
  // so hand-edited room dimensions (customLayout) are cleared for that concept.
  const regenerate = () => { design.customLayout = null; design.customRoomEdits = false; };
  if (/(add|extra|another|more).*bedroom/.test(text)) {
    if (brief.beds >= 6) return "Six bedrooms is the maximum in this prototype.";
    brief.beds++;
    regenerate();
    return "Added a bedroom. Edited room dimensions were reset to the generated plan.";
  }
  if (/(remove|fewer|less).*bedroom/.test(text)) {
    if (brief.beds <= 1) return "A house needs at least one bedroom.";
    brief.beds--;
    regenerate();
    return "Removed a bedroom. Edited room dimensions were reset to the generated plan.";
  }
  if (/(add|extra).*bathroom/.test(text)) {
    brief.baths = Math.min(5, brief.baths + 1);
    regenerate();
    return "Added a bathroom. Edited room dimensions were reset to the generated plan.";
  }
  if (/solar/.test(text)) {
    brief.solar = !turnsOff;
    return brief.solar ? "Added solar panels to the roof." : "Removed solar panels.";
  }
  if (/pool/.test(text)) {
    brief.pool = !turnsOff;
    return brief.pool ? "Added a pool." : "Removed the pool.";
  }
  if (/balcon/.test(text)) {
    brief.balcony = true;
    return design.concept.layout == stackedLayout
      ? "Added a balcony over the entrance."
      : "A balcony needs an upper floor. Only the Stacked House has one.";
  }
  if (/roof/.test(text)) {
    const next = /flat/.test(text)
      ? "flat"
      : /gable|pitch|hip/.test(text)
        ? "gable"
        : /mono|skillion|slope/.test(text)
          ? "mono"
          : ROOF_TYPES[(ROOF_TYPES.indexOf(design.roof) + 1) % 3]; // no type named: cycle to the next one
    design.roof = next;
    return "Roof changed to " + next + ".";
  }
  if (/garage/.test(text)) {
    brief.garage = turnsOff ? 0 : /single|one/.test(text) ? 1 : 2;
    regenerate();
    return "Garage set to " + ["none", "single", "double"][brief.garage] + ". Edited room dimensions were reset to the generated plan.";
  }
  if (/(reduce|smaller|less).*(area|size)/.test(text)) {
    brief.baths = Math.max(1, brief.baths - 1);
    brief.closet = false;
    regenerate();
    return "Reduced area by dropping a bathroom and the walk-in closet.";
  }
  if (/(reduce|lower|cut|cheap).*(cost|price|budget)|cheaper/.test(text)) {
    if (brief.quality == "premium") {
      brief.quality = "standard";
      return "Moved to standard finishes.";
    }
    if (brief.quality == "standard") {
      brief.quality = "basic";
      return "Moved to basic finishes.";
    }
    if (brief.pool) {
      brief.pool = false;
      return "Already basic finish, so the pool was removed.";
    }
    return "Nothing further to cut without changing the design.";
  }
  if (/(two|2|double)[- ]stor/.test(text)) {
    state.current = 1;
    state.floor = 0;
    return "Switched to the two-storey Stacked House concept.";
  }
  if (/kitchen/.test(text)) return "Resizing the kitchen is not in this prototype yet.";
  return "Not understood. Try: add a bedroom, add solar panels, change the roof, remove the pool, single garage, reduce cost.";
}
