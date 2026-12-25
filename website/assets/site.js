const $ = (s) => document.querySelector(s);
const mobileNav = matchMedia("(max-width: 800px)");
const hoverCapable = matchMedia("(any-hover: hover)");
const phoneNav = matchMedia("(max-width: 600px)");
const dock = $(".dock");
const dockButtons = [...dock.querySelectorAll("button")];
dock.hidden = false;
let activeMenu, closeTimer;

function mouseHover(event) {
  return hoverCapable.matches && event.pointerType === "mouse";
}

function closeMenu() {
  clearTimeout(closeTimer);
  if (!activeMenu) return;
  activeMenu.button.setAttribute("aria-expanded", "false");
  activeMenu.panel.inert = true;
  activeMenu.panel.hidden = true;
  dock.style.removeProperty("--open-slot");
  activeMenu = null;
}

function openMenu(button, panel, mode) {
  clearTimeout(closeTimer);
  if (activeMenu?.button !== button) closeMenu();
  activeMenu = { button, panel, mode };
  if (dock.contains(button)) {
    dock.style.setProperty("--open-slot", dockButtons.indexOf(button));
  }
  button.setAttribute("aria-expanded", "true");
  panel.inert = false;
  panel.hidden = false;
  if (mode === "keyboard") panel.querySelector("a").focus();
}

document.querySelectorAll("nav button").forEach((button) => {
  const panel = document.getElementById(button.getAttribute("aria-controls"));
  const group = button.closest(".dropdown");
  if (group) {
    group.addEventListener("pointerenter", (event) => {
      if (!mouseHover(event)) return;
      if (activeMenu?.panel.contains(document.activeElement)) return;
      openMenu(button, panel, "hover");
    });
    group.addEventListener("pointerleave", (event) => {
      if (
        mouseHover(event) &&
        activeMenu?.button === button &&
        activeMenu.mode === "hover" &&
        !panel.contains(document.activeElement)
      )
        closeTimer = setTimeout(closeMenu, 120);
    });
  }
  button.addEventListener("click", (event) => {
    if (group && mouseHover(event) && event.detail) return;
    if (activeMenu?.button === button && activeMenu.mode !== "hover")
      closeMenu();
    else openMenu(button, panel, event.detail ? "tap" : "keyboard");
  });
  button.addEventListener("keydown", (event) => {
    if (
      event.key !== "ArrowDown" &&
      !(event.key === "ArrowUp" && dock.contains(button))
    )
      return;
    event.preventDefault();
    openMenu(button, panel, "keyboard");
  });
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && activeMenu) {
    const { button, panel } = activeMenu;
    if (panel.contains(document.activeElement)) button.focus();
    closeMenu();
  }
});
for (const event of ["click", "focusin"]) {
  document.addEventListener(event, ({ target }) => {
    if (!activeMenu) return;
    const { button, panel } = activeMenu;
    if (
      (!button.contains(target) && !panel.contains(target)) ||
      (event === "click" && target.closest("a"))
    )
      closeMenu();
    else if (panel.contains(target)) clearTimeout(closeTimer);
  });
}
phoneNav.addEventListener("change", closeMenu);
mobileNav.addEventListener("change", closeMenu);
hoverCapable.addEventListener("change", closeMenu);

document.querySelectorAll(".copy").forEach(
  (button) =>
    (button.onclick = async () => {
      const status = button.querySelector("span"),
        code = button.previousElementSibling;
      try {
        await navigator.clipboard.writeText(code.textContent);
        status.textContent = "✓ Copied";
      } catch {
        getSelection().selectAllChildren(code);
        status.textContent = "Select and copy";
      }
      clearTimeout(button.timer);
      button.timer = setTimeout(() => (status.textContent = ""), 1800);
    }),
);
const commands = [
  "uv tool install envstash",
  "pipx install envstash",
  "pip install envstash",
  "uvx envstash init",
];
const help = [
  $(".example p")?.textContent,
  "Encrypt .env locally and upload it to your bucket. Confirm before replacing an existing object.",
  "Retrieve the file for this repository and decrypt it locally. Confirm before replacing an existing file.",
  "Confirm deletion and verify your master password to remove the remote object.",
  "Remove your local configuration directory and print the command to uninstall the package.",
];
document.querySelectorAll(".choices").forEach((group) => {
  const buttons = group.querySelectorAll("button");
  buttons.forEach(
    (b, i) =>
      (b.onclick = () => {
        buttons.forEach((x) => x.setAttribute("aria-pressed", x === b));
        if (group.closest("figure")) {
          $("figure").classList.toggle("reverse", i === 1);
          $("figcaption code").textContent =
            "envstash " + b.textContent.toLowerCase();
        } else if (group.closest(".picker"))
          $(".picker code").textContent = commands[i];
        else {
          $(".example code").textContent = "envstash " + b.textContent;
          $(".example p").textContent = help[i];
        }
      }),
  );
});
const targets = [...document.querySelectorAll('aside a[href^="#"]')];
function track() {
  const current =
    targets.filter((a) => $(a.hash).getBoundingClientRect().top < 160).pop() ||
    targets[0];
  targets.forEach((a) =>
    a === current
      ? a.setAttribute("aria-current", "location")
      : a.removeAttribute("aria-current"),
  );
}
track();
addEventListener("scroll", track, { passive: true });
document
  .querySelectorAll(".pageindex a")
  .forEach((a) => (a.onclick = () => ($(".pageindex").open = false)));
document.querySelectorAll(".picker code, .example p").forEach((node) => {
  new MutationObserver(() => {
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
      node.animate([{ opacity: 0.35 }, { opacity: 1 }], { duration: 220 });
  }).observe(node, { childList: true });
});
