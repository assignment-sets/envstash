(() => {
  const word = document.querySelector(".intro h1 em");
  const caption = document.querySelector("#overview figcaption");
  if (!word || !caption || !CSS.supports("selector(:has(*))")) return;

  const motion = matchMedia(
    "screen and (prefers-reduced-motion: no-preference) and (forced-colors: none)",
  );
  const text = word.textContent;
  const prefix = document.createElement("span");
  prefix.className = "typing-prefix";
  prefix.setAttribute("aria-hidden", "true");
  prefix.hidden = true;
  word.append(prefix);

  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "typing-toggle";
  caption.append(toggle);

  let paused = false;
  let visible = true;
  let timer;

  function show(count, deleting = false) {
    prefix.dataset.text = text.slice(0, count);
    const full = count === text.length;
    const erase = full || (deleting && count > 0);
    const delay = full ? 2800 : count === 0 ? 300 : erase ? 85 : 155;
    timer = setTimeout(() => show(count + (erase ? -1 : 1), erase), delay);
  }

  function sync() {
    clearTimeout(timer);
    toggle.hidden = !motion.matches;
    toggle.title = paused ? "Resume heading animation" : "Pause heading animation";
    toggle.setAttribute("aria-label", toggle.title);
    toggle.classList.toggle("resume", paused);
    prefix.hidden = paused || !motion.matches || document.hidden || !visible;
    if (!prefix.hidden) show(1);
  }

  toggle.addEventListener("click", () => {
    paused = !paused;
    sync();
  });
  motion.addEventListener("change", sync);
  document.addEventListener("visibilitychange", sync);
  new IntersectionObserver(([entry]) => {
    if (visible === entry.isIntersecting) return;
    visible = entry.isIntersecting;
    sync();
  }).observe(word);
  sync();
})();
