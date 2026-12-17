
/* OryzAI UI enhancement only. Existing API requests remain in app.js. */
document.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  const input = $("photo-input"), drop = $("dropzone"), preview = $("photo-preview");
  const placeholder = $("dropzone-placeholder"), clear = $("clear-photo"), filename = $("file-name");
  const form = $("analyze-form"), submit = $("submit-analyze"), loading = $("ory-loading");
  const empty = $("result-empty"), content = $("result-content"), result = $("result-panel");
  const comp = $("composition-list"), visual = $("composition-visual");
  const annotated = $("annotated-image");
  let previousPreview = null, dragDepth = 0;
  const allowed = new Set(["image/jpeg","image/jpg","image/png","image/bmp","image/webp"]);
  function showError(message) {
    $("form-error").textContent = message;
    $("form-error").classList.remove("hidden");
  }
  function releasePreview() {
    if (previousPreview && previousPreview.startsWith("blob:")) URL.revokeObjectURL(previousPreview);
    previousPreview = null;
  }
  function resetPhoto() {
    releasePreview();
    input.value = "";
    preview.removeAttribute("src");
    preview.classList.add("hidden");
    placeholder.classList.remove("hidden");
    clear.classList.add("hidden");
    filename.textContent = "Belum ada foto";
  }
  input.addEventListener("change", () => {
    releasePreview();
    const file = input.files?.[0];
    if (!file) { resetPhoto(); return; }
    previousPreview = preview.getAttribute("src");
    if (!allowed.has(file.type) || file.size === 0) {
      resetPhoto();
      showError("Pilih foto JPG, PNG, BMP, atau WEBP yang tidak kosong.");
      return;
    }
    filename.textContent = file.name;
    clear.classList.remove("hidden");
    $("form-error").classList.add("hidden");
  });
  const camera=$("camera-input"), cameraButton=$("camera-button");
  cameraButton.addEventListener("click",()=>camera.click());
  camera.addEventListener("change",()=>{
    const file=camera.files?.[0];
    if(!file)return;
    if(!allowed.has(file.type)||!file.size){showError("Format foto kamera belum didukung. Pilih foto JPG, PNG, BMP, atau WEBP."); camera.value="";return;}
    try{const transfer=new DataTransfer();transfer.items.add(file);input.files=transfer.files;input.dispatchEvent(new Event("change",{bubbles:true}));}
    catch{showError("Silakan unggah foto melalui tombol pilih foto.");}
    camera.value="";
  });
  clear.addEventListener("click", () => { resetPhoto(); $("form-error").classList.add("hidden"); input.focus(); });
  drop.addEventListener("dragenter", e => { e.preventDefault(); dragDepth++; if (!submit.disabled) drop.classList.add("dragging"); });
  drop.addEventListener("dragover", e => { e.preventDefault(); if(e.dataTransfer) e.dataTransfer.dropEffect = submit.disabled ? "none" : "copy"; });
  drop.addEventListener("dragleave", e => { e.preventDefault(); if (--dragDepth <= 0) {dragDepth=0;drop.classList.remove("dragging");} });
  drop.addEventListener("drop", e => {
    e.preventDefault(); dragDepth=0; drop.classList.remove("dragging");
    if(submit.disabled) return;
    const file=e.dataTransfer?.files?.[0];
    if(!file) return;
    if(!allowed.has(file.type)||!file.size){showError("Format foto tidak didukung atau file kosong.");return;}
    try { const transfer=new DataTransfer(); transfer.items.add(file); input.files=transfer.files; input.dispatchEvent(new Event("change",{bubbles:true})); }
    catch { showError("Silakan pilih foto melalui tombol unggah."); }
  });
  // Original handler still owns FormData, fetch and rendering.
  form.addEventListener("submit", () => {
    if (!input.files?.length || submit.disabled) return;
    annotated.removeAttribute("src");
    content.classList.add("hidden");
    empty.classList.remove("hidden");
    visual.classList.add("hidden");
    comp.replaceChildren();
  }, true);
  function syncLoading() {
    const busy=submit.disabled;
    loading.classList.toggle("hidden",!busy);
    result.setAttribute("aria-busy",String(busy));
    empty.classList.toggle("hidden",busy || !content.classList.contains("hidden"));
    clear.disabled=busy;
    cameraButton.disabled=busy;
    input.disabled=busy;
  }
  new MutationObserver(syncLoading).observe(submit,{attributes:true,attributeFilter:["disabled"]});
  new MutationObserver(syncLoading).observe(content,{attributes:true,attributeFilter:["class"]});
  // Donut uses ONLY the composition already rendered by Gustav's original JS.
  const palette=["#799c3c","#e1b34e","#9cbd77","#b98256","#b5c78e","#9d8268","#d7ce92","#6f9280"];
  function updateChart() {
    const bars=[...comp.querySelectorAll(".comp-bar-fill")];
    const values=bars.map(b=>Math.max(0,parseFloat(b.style.width)||0));
    const sum=values.reduce((a,b)=>a+b,0);
    if(!sum){visual.classList.add("hidden");return;}
    let offset=0;
    const segments=bars.map((bar,i)=>{
      const color=palette[i%palette.length], start=offset;
      offset+=values[i]/sum*100;
      bar.style.backgroundColor=color;
      return `${color} ${start}% ${Math.min(100,offset)}%`;
    });
    $("composition-donut").style.background=`conic-gradient(${segments.join(",")})`;
    $("donut-total").textContent=$("metric-grains").textContent.replace(/\s*butir\s*$/,"");
    visual.classList.remove("hidden");
  }
  new MutationObserver(updateChart).observe(comp,{childList:true});
  // Guide navigation is visual only; reuse the existing tab click handler.
  $("guide-nav").addEventListener("click",()=>{
    $("tab-btn-analyze").click();
    $("photo-guide").scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth",block:"start"});
  });
  const tabs=[...document.querySelectorAll(".tab-btn")];
  const syncTabs=()=>tabs.forEach(t=>{if(t.classList.contains("active")) t.setAttribute("aria-current","page");else t.removeAttribute("aria-current");});
  tabs.forEach(t=>t.addEventListener("click",syncTabs));syncTabs();
  window.addEventListener("pagehide",releasePreview);
  syncLoading();
});
