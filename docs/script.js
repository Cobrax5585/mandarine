(() => {
  const root = document.documentElement;
  const toast = document.querySelector(".download-toast");
  const releaseMeta = document.querySelector('meta[name="mandarine-github-repository"]');

  root.classList.add("js");

  const getReleaseBase = () => {
    const configuredRepository = releaseMeta?.content.trim();
    if (configuredRepository && /^[\w.-]+\/[\w.-]+$/.test(configuredRepository)) {
      return `https://github.com/${configuredRepository}/releases/latest/download/`;
    }

    const githubPagesOwner = window.location.hostname.match(/^([\w-]+)\.github\.io$/i)?.[1];
    const projectName = window.location.pathname.split("/").filter(Boolean)[0];
    if (githubPagesOwner && projectName) {
      return `https://github.com/${githubPagesOwner}/${projectName}/releases/latest/download/`;
    }
    return null;
  };

  const releaseBase = getReleaseBase();
  const macCard = document.querySelector('[data-platform="macos"]');
  const macLinks = [...document.querySelectorAll(".js-release-download")];
  if (releaseBase) {
    macLinks.forEach((link) => {
      link.href = `${releaseBase}${encodeURIComponent(link.dataset.asset)}`;
      link.removeAttribute("aria-disabled");
      link.setAttribute("download", "");
    });
    document.querySelectorAll(
      '.js-release-download:not([data-asset^="Mandarine-macos-"])',
    ).forEach((link) => {
      link.href = `${releaseBase}${encodeURIComponent(link.dataset.asset)}`;
    });
    const status = macCard?.querySelector(".platform-status");
    const detail = macCard?.querySelector(".mac-status-detail");
    if (status) {
      status.textContent = "Paquets liés aux releases";
      status.classList.remove("platform-status-pending");
    }
    if (detail) detail.textContent = "Téléchargements servis par GitHub Releases.";
  }

  const platform =
    /mac/i.test(navigator.userAgent) || /mac/i.test(navigator.platform)
      ? "macos"
      : /linux/i.test(navigator.userAgent) || /linux/i.test(navigator.platform)
        ? "linux"
        : /win/i.test(navigator.userAgent) || /win/i.test(navigator.platform)
          ? "windows"
          : null;
  if (platform) {
    document.querySelector(`[data-platform="${platform}"]`)?.classList.add("is-recommended");
  }

  const revealItems = document.querySelectorAll(
    ".platform-card, .format-card, .install-steps li, .faq-list details, .final-cta",
  );
  if ("IntersectionObserver" in window) {
    const revealObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 },
    );
    revealItems.forEach((item, index) => {
      item.classList.add("reveal");
      item.style.setProperty("--reveal-delay", `${(index % 4) * 55}ms`);
      revealObserver.observe(item);
    });
  }

  const demo = document.querySelector(".conversion-row");
  const examples = [
    { source: "rapport.pdf", input: "PDF", output: "DOCX" },
    { source: "vacances.png", input: "PNG", output: "WEBP" },
    { source: "ma-piste.wav", input: "WAV", output: "MP3" },
  ];
  let exampleIndex = 0;
  if (demo && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    window.setInterval(() => {
      exampleIndex = (exampleIndex + 1) % examples.length;
      const example = examples[exampleIndex];
      demo.querySelector(".mini-file .file-icon").textContent = example.input;
      demo.querySelector(".mini-file > span:last-child").textContent = example.source;
      demo.querySelector(".format-pill").firstChild.textContent = example.output;
      demo.classList.remove("demo-change");
      requestAnimationFrame(() => demo.classList.add("demo-change"));
    }, 3200);
  }

  let toastTimer;
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a.platform-download, a.header-download, .hero-actions .button, .final-cta .button");
    if (!link || link.getAttribute("aria-disabled") === "true") {
      if (link?.getAttribute("aria-disabled") === "true" && toast) {
        event.preventDefault();
        toast.textContent = "Les paquets macOS seront proposés après leur publication.";
        toast.classList.add("is-visible");
        window.clearTimeout(toastTimer);
        toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 3200);
      }
      return;
    }

    const label = link.textContent.trim().replace(/\s+/g, " ");
    if (toast && /\.(msi|appimage|dmg)(?:$|[?#])/i.test(link.href)) {
      toast.textContent = `Votre téléchargement démarre : ${label}`;
      toast.classList.add("is-visible");
      window.clearTimeout(toastTimer);
      toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 3200);
    }
  });

  const visual = document.querySelector(".hero-visual");
  if (visual && window.matchMedia("(pointer: fine)").matches) {
    visual.addEventListener("pointermove", (event) => {
      const bounds = visual.getBoundingClientRect();
      const x = (event.clientX - bounds.left) / bounds.width - 0.5;
      const y = (event.clientY - bounds.top) / bounds.height - 0.5;
      const windowCard = visual.querySelector(".app-window");
      windowCard.style.setProperty("--tilt-x", `${-y * 2}deg`);
      windowCard.style.setProperty("--tilt-y", `${x * 2}deg`);
      windowCard.classList.add("is-tilting");
    });
    visual.addEventListener("pointerleave", () => {
      visual.querySelector(".app-window").classList.remove("is-tilting");
    });
  }
})();
