const themeStorageKey = "transit-dashboard-theme";
const availableThemes = new Set(["ocean", "forest", "violet", "midnight"]);
const themeSelector = document.querySelector("#theme-selector");

if (!(themeSelector instanceof HTMLSelectElement)) {
  throw new Error("The dashboard theme selector is missing.");
}

function applyTheme(theme) {
  if (!availableThemes.has(theme)) {
    throw new Error(`Unknown dashboard theme: ${theme}`);
  }

  document.body.dataset.theme = theme;
  themeSelector.value = theme;
}

try {
  const savedTheme = window.localStorage.getItem(themeStorageKey);
  if (savedTheme && availableThemes.has(savedTheme)) {
    applyTheme(savedTheme);
  }
} catch (error) {
  console.warn("Could not load the saved dashboard theme.", error);
}

themeSelector.addEventListener("change", () => {
  const selectedTheme = themeSelector.value;
  applyTheme(selectedTheme);

  try {
    window.localStorage.setItem(themeStorageKey, selectedTheme);
  } catch (error) {
    console.warn("Could not save the selected dashboard theme.", error);
  }
});
