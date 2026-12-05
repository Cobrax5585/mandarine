(() => {
  const search = document.querySelector("#format-search");
  const count = document.querySelector("#format-count");
  const cards = [...document.querySelectorAll(".format-category")];
  const filters = [...document.querySelectorAll(".filter")];
  let activeCategory = "all";

  const updateCatalog = () => {
    const term = search.value.trim().toLocaleLowerCase("fr");
    let visibleCount = 0;

    cards.forEach((card) => {
      const categoryMatches =
        activeCategory === "all" || card.dataset.category === activeCategory;
      const entries = [...card.querySelectorAll(".extension-list li")];
      let categoryVisibleCount = 0;

      entries.forEach((entry) => {
        const matches = categoryMatches &&
          entry.textContent.toLocaleLowerCase("fr").includes(term);
        entry.hidden = !matches;
        if (matches) {
          visibleCount += 1;
          categoryVisibleCount += 1;
        }
      });

      card.hidden = categoryVisibleCount === 0;
      if (term || activeCategory !== "all") {
        card.open = categoryVisibleCount > 0;
      }
    });

    count.textContent = `${visibleCount} extension${visibleCount === 1 ? "" : "s"} affichée${visibleCount === 1 ? "" : "s"}`;
  };

  const setActiveFilter = (selectedFilter) => {
    filters.forEach((filter) => {
      const selected = filter === selectedFilter;
      filter.classList.toggle("is-active", selected);
      filter.setAttribute("aria-pressed", String(selected));
    });
  };

  search.addEventListener("input", updateCatalog);
  filters.forEach((filter) => {
    filter.addEventListener("click", () => {
      activeCategory = filter.dataset.filter;
      setActiveFilter(filter);
      updateCatalog();
    });
  });

  document.querySelectorAll(".preview-card").forEach((card) => {
    card.addEventListener("click", () => {
      activeCategory = "all";
      setActiveFilter(filters.find((filter) => filter.dataset.filter === "all"));
      search.value = card.dataset.format;
      updateCatalog();
      document.querySelector("#formats").scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  const converterInput = document.querySelector("#converter-file");
  const converterDrop = document.querySelector("#converter-drop");
  const converterName = document.querySelector("#converter-file-name");
  const converterFormat = document.querySelector("#converter-format");
  const converterSubmit = document.querySelector("#converter-submit");
  const converterStatus = document.querySelector("#converter-status");
  const supportedImageExtensions = new Set([
    "png", "jpg", "jpeg", "webp", "bmp", "gif", "tif", "tiff", "svg", "ico",
  ]);
  let converterFile = null;

  const selectConverterFile = (file) => {
    if (!file) {
      return;
    }

    const extension = file.name.split(".").pop().toLowerCase();
    if (!file.type.startsWith("image/") && !supportedImageExtensions.has(extension)) {
      converterStatus.textContent = "Veuillez choisir un fichier image pris en charge.";
      converterFile = null;
      converterSubmit.disabled = true;
      return;
    }

    converterFile = file;
    converterName.textContent = file.name;
    converterSubmit.disabled = false;
    converterStatus.textContent = `${file.name} · prêt à être converti sur cet ordinateur.`;
  };

  converterInput.addEventListener("change", () => {
    selectConverterFile(converterInput.files[0]);
  });

  ["dragenter", "dragover"].forEach((eventName) => {
    converterDrop.addEventListener(eventName, (event) => {
      event.preventDefault();
      converterDrop.classList.add("is-dragging");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    converterDrop.addEventListener(eventName, (event) => {
      event.preventDefault();
      converterDrop.classList.remove("is-dragging");
    });
  });

  converterDrop.addEventListener("drop", (event) => {
    selectConverterFile(event.dataTransfer.files[0]);
  });

  const canvasToBlob = (canvas, type, quality) => new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => blob ? resolve(blob) : reject(new Error("Le navigateur n’a pas pu créer l’image.")),
      type,
      quality,
    );
  });

  const createIcoBlob = async (canvas) => {
    const iconCanvas = document.createElement("canvas");
    iconCanvas.width = 256;
    iconCanvas.height = 256;
    const context = iconCanvas.getContext("2d");
    const scale = Math.min(256 / canvas.width, 256 / canvas.height);
    const width = Math.max(1, Math.round(canvas.width * scale));
    const height = Math.max(1, Math.round(canvas.height * scale));
    context.drawImage(
      canvas,
      Math.round((256 - width) / 2),
      Math.round((256 - height) / 2),
      width,
      height,
    );

    const png = await canvasToBlob(iconCanvas, "image/png");
    const pngBytes = await png.arrayBuffer();
    const header = new ArrayBuffer(22);
    const view = new DataView(header);
    view.setUint16(2, 1, true);
    view.setUint16(4, 1, true);
    view.setUint8(6, 0);
    view.setUint8(7, 0);
    view.setUint16(10, 1, true);
    view.setUint16(12, 32, true);
    view.setUint32(14, pngBytes.byteLength, true);
    view.setUint32(18, 22, true);
    return new Blob([header, pngBytes], { type: "image/x-icon" });
  };

  const createSvgBlob = async (canvas) => {
    const png = await canvasToBlob(canvas, "image/png");
    const dataUrl = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(new Error("Impossible de préparer l’image SVG."));
      reader.readAsDataURL(png);
    });
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${canvas.width}" height="${canvas.height}" viewBox="0 0 ${canvas.width} ${canvas.height}"><image width="${canvas.width}" height="${canvas.height}" href="${dataUrl}"/></svg>`;
    return new Blob([svg], { type: "image/svg+xml" });
  };

  const downloadBlob = (blob, filename) => {
    const downloadUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = downloadUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(downloadUrl);
  };

  converterSubmit.addEventListener("click", async () => {
    if (!converterFile) {
      return;
    }

    converterSubmit.disabled = true;
    converterStatus.textContent = "Conversion locale en cours…";
    let image;

    try {
      if ("createImageBitmap" in window) {
        image = await createImageBitmap(converterFile);
      } else {
        const sourceUrl = URL.createObjectURL(converterFile);
        try {
          image = await new Promise((resolve, reject) => {
            const img = new Image();
            img.onload = () => resolve(img);
            img.onerror = () => reject(new Error("Le navigateur ne peut pas lire cette image."));
            img.src = sourceUrl;
          });
        } finally {
          URL.revokeObjectURL(sourceUrl);
        }
      }

      const width = image.width || image.naturalWidth;
      const height = image.height || image.naturalHeight;
      if (!width || !height) {
        throw new Error("L’image n’a pas de dimensions valides.");
      }
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const context = canvas.getContext("2d");

      if (converterFormat.value === "image/jpeg") {
        context.fillStyle = "#ffffff";
        context.fillRect(0, 0, width, height);
      }
      context.drawImage(image, 0, 0, width, height);

      const output = {
        "image/png": { extension: "png", create: () => canvasToBlob(canvas, "image/png") },
        "image/jpeg": { extension: "jpg", create: () => canvasToBlob(canvas, "image/jpeg", 0.92) },
        "image/webp": { extension: "webp", create: () => canvasToBlob(canvas, "image/webp", 0.92) },
        "image/x-icon": { extension: "ico", create: () => createIcoBlob(canvas) },
        "image/svg+xml": { extension: "svg", create: () => createSvgBlob(canvas) },
      }[converterFormat.value];
      const blob = await output.create();
      const baseName = converterFile.name.replace(/\.[^.]+$/, "") || "image";
      const filename = `${baseName}-convertie.${output.extension}`;
      downloadBlob(blob, filename);
      converterStatus.textContent = `Conversion terminée : ${filename}`;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Erreur inconnue.";
      converterStatus.textContent = `Conversion impossible : ${message}`;
    } finally {
      if (image && typeof image.close === "function") {
        image.close();
      }
      converterSubmit.disabled = false;
    }
  });

  updateCatalog();
})();
