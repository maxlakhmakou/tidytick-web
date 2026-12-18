const codes = { English:"en", Danish:"da", Dutch:"nl", French:"fr", German:"de", Italian:"it",
  Norwegian:"no", Portuguese:"pt", Spanish:"es", Swedish:"sv", Turkish:"tr", Vietnamese:"vi",
  "Chinese (simplified)":"zh-Hans", "Chinese (traditional)":"zh-Hant", Japanese:"ja", Korean:"ko",
  Polish:"pl", Russian:"ru", Ukrainian:"uk", Arabic:"ar", Hindi:"hi" };

export function renderNames(names, lang) {
  const labels = new Intl.DisplayNames(lang, {type:"language"});
  const list = names.map(name => {
    const code = Object.hasOwn(codes, name) ? codes[name] : null;
    const label = code ? labels.of(code) : name;
    return { label, native: code ? new Intl.DisplayNames(code, {type:"language"}).of(code) : name };
  }).sort((a,b) => a.label.localeCompare(b.label,lang));
  return list.map(({label,native}) =>
    "<li><bdi>" + label + "</bdi>" + (label === native ? "" : " <small><bdi>" + native + "</bdi></small>") + "</li>").join("");
}
