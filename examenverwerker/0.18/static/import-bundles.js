/*
 * Gemeenschappelijke bestandslogica voor het groeperen van examendocumenten.
 *
 * Dit bestand is bewust onafhankelijk van de gebruikersinterface gehouden:
 * daardoor kan dezelfde functie in de browser én in een kleine Node.js-
 * regressietest worden gebruikt. Zo testen we de echte bundelcode en niet
 * alleen een kopie of een tekstuele aanname over de reguliere expressies.
 */
(function (root, factory) {
  "use strict";

  const api = factory();

  // In Node.js exporteren we de functie voor de regressietest. In de browser
  // plaatsen we haar op window zodat app.js haar na dit script kan gebruiken.
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.ExamenImportBundles = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  /**
   * Bepaal de gemeenschappelijke examenbasis van een PDF-bestandsnaam.
   *
   * De suffixen zijn vastgelegd in de importafspraken:
   *   -o  opgaven
   *   -u  uitwerkbijlage
   *   -c  correctievoorschrift
   *   -a  aanvulling correctievoorschrift
   *
   * Een samengestelde naam als "-c-a-aanvulling" hoort eveneens bij dezelfde
   * examenbasis. De PDF-extensie wordt altijd eerst verwijderd; anders staat
   * de documentcode niet aan het einde en ontstaan onbedoeld losse examens.
   *
   * De functie accepteert bewust alleen een bestandsnaam (geen File-object),
   * zodat zij zonder browseromgeving getest en hergebruikt kan worden.
   */
  function importBundleKey(filename) {
    // Zet null/undefined veilig om naar een lege string en verwijder de
    // extensie vóórdat we naar een documentcode aan het einde zoeken.
    let stem = String(filename ?? "").replace(/\.pdf$/i, "").trim();

    // De aanvulling kan als "-c-a" of "-c-a-aanvulling" zijn aangeleverd.
    // Verwijder de hele aanvullingcode in één keer, niet alleen de laatste -a.
    stem = stem.replace(/-c-a[\w.-]*$/i, "");

    // De code staat niet altijd direct vóór de extensie. Sommige officiële
    // opgavenbestanden eindigen bijvoorbeeld op "-o-spr". Alles ná de
    // documentcode is een distributie-/bronvariant en hoort niet bij de
    // examenidentiteit. Door de code plus eventuele staart te verwijderen,
    // vallen "...-o-spr.pdf" en "...-c.pdf" in dezelfde examenbundel.
    stem = stem.replace(/-(?:o|u|c|a)(?:-[\\w.-]*)?$/i, "");

    // Bestandsnamen uit Windows kunnen hoofdletters bevatten. Normaliseer
    // de sleutel zodat dezelfde examenbestanden altijd in één bundel vallen.
    return stem.normalize("NFC").toLocaleLowerCase("nl-NL");
  }

  return { importBundleKey };
});
