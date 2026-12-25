const $ = (s) => document.querySelector(s);
const menu = $("#index"),
  triggers = [...document.querySelectorAll("nav button")];
let opener;
function closeMenu() {
  if (!opener) return;
  opener.setAttribute("aria-expanded", "false");
  menu.hidden = true;
  opener = null;
}
triggers.forEach(
  (button, i) =>
    (button.onclick = () => {
      const wasOpen = opener === button;
      closeMenu();
      if (wasOpen) return;
      opener = button;
      button.setAttribute("aria-expanded", "true");
      menu.hidden = false;
      const columns = menu.querySelectorAll("strong");
      columns.forEach((c, j) => (c.style.color = i === j ? "var(--red)" : ""));
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
        menu.animate(
          [
            { opacity: 0, transform: "translateY(-8px)" },
            { opacity: 1, transform: "none" },
          ],
          { duration: 200 },
        );
      (columns[i] || columns[0]).parentElement
        .querySelector("a")
        .focus({ preventScroll: true });
    }),
);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && opener) {
    opener.focus();
    closeMenu();
  }
});
for (const event of ["click", "focusin"])
  document.addEventListener(event, (e) => {
    if (
      !e.target.closest("header") ||
      (event === "click" && e.target.closest("a"))
    )
      closeMenu();
  });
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
