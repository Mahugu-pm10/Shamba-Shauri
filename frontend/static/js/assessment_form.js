// Shows only the symptom checklist for the currently selected crop, and
// clears checkboxes in the other (hidden) checklists so a symptom checked
// under one crop is never silently submitted under a different one.
(function () {
  const cropSelect = document.getElementById("cropSelect");
  const groups = document.querySelectorAll(".symptom-group");
  const placeholder = document.getElementById("symptomPlaceholder");
  if (!cropSelect || !groups.length) return;

  function showForCrop(crop) {
    let anyShown = false;
    groups.forEach((group) => {
      const isMatch = group.dataset.crop === crop;
      group.style.display = isMatch ? "" : "none";
      if (!isMatch) {
        group.querySelectorAll("input[type=checkbox]").forEach((cb) => (cb.checked = false));
      } else {
        anyShown = true;
      }
    });
    if (placeholder) placeholder.style.display = anyShown ? "none" : "";
  }

  cropSelect.addEventListener("change", () => showForCrop(cropSelect.value));

  // On initial load (e.g. after a validation error re-render), sync to whatever is already selected.
  if (cropSelect.value) showForCrop(cropSelect.value);
})();
