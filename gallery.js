// Builds the collage from photos.json, which lists photos newest first.
const collage = document.getElementById("collage");

// How far ahead to look for a photo of the other shape to share a row with.
const LOOK_AHEAD = 6;

const isTall = (photo) => photo.height > photo.width;

// Pairs photos into rows, mixing tall and wide ones while roughly keeping their order.
function makeRows(photos) {
  const left = [...photos];
  const rows = [];
  let tallOnRight = true;
  while (left.length) {
    const first = left.shift();
    if (!left.length) {
      rows.push([first]);
      break;
    }
    let match = left.findIndex((photo) => isTall(photo) !== isTall(first));
    // A tall photo takes the next wide one; a wide photo only takes a nearby tall one.
    if (match < 0 || (!isTall(first) && match >= LOOK_AHEAD)) match = 0;
    const row = [first, ...left.splice(match, 1)];
    if (isTall(row[0]) !== isTall(row[1])) {
      // Alternate which side the tall photo is on.
      row.sort((a, b) => (isTall(a) - isTall(b)) * (tallOnRight ? 1 : -1));
      tallOnRight = !tallOnRight;
    }
    rows.push(row);
  }
  return rows;
}

function photoElement(photo, index) {
  const link = document.createElement("a");
  link.href = "photos/" + encodeURIComponent(photo.name); // click for full size
  // Widths in proportion to shape gives every photo in a row the same height.
  link.style.flexGrow = (100 * photo.width) / photo.height;

  const img = document.createElement("img");
  img.alt = photo.name.replace(/\.[^.]+$/, "");
  img.width = photo.width;
  img.height = photo.height;
  img.loading = index < 8 ? "eager" : "lazy"; // the rest load as you scroll
  img.decoding = "async";
  img.src = "thumbs/" + photo.thumb;
  link.append(img);
  return link;
}

async function start() {
  const response = await fetch("photos.json", { cache: "no-cache" });
  const photos = await response.json();
  if (!photos.length) {
    collage.textContent = "No photos yet.";
    return;
  }
  let index = 0;
  for (const photos_in_row of makeRows(photos)) {
    const row = document.createElement("div");
    row.className = "row";
    row.append(...photos_in_row.map((photo) => photoElement(photo, index++)));
    if (photos_in_row.length === 1 && isTall(photos_in_row[0])) row.classList.add("lone-tall");
    collage.append(row);
  }
}

start().catch(() => { collage.textContent = "Couldn't load the photos."; });
