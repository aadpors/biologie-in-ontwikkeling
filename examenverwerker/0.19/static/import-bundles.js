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

    // Bij officiële examenbestanden staat de documentcode direct na het
    // jaartal en tijdvak. Er kan daarna nog een broncode volgen, zoals "-spr".
    // Veranker de herkenning daarom aan jaar + tijdvak. Dat is essentieel:
    // de losse "-a-" vóór het jaartal is géén documentcode en mag niet worden
    // aangezien voor de aanvulling op het correctievoorschrift.
    const officialExamSuffix = stem.match(
      /^(.*-(?:20\d{2}|\d{2})-(?:[123]|tv[123]))-(o|u|c|a)(?:-[\w.-]*)?$/i
    );
    if (officialExamSuffix) {
      stem = officialExamSuffix[1];
    } else {
      // Eenvoudige, niet-officiële namen behouden hun eerdere ondersteuning.
      stem = stem.replace(/-(?:o|u|c|a)$/i, "");
    }

    // Bestandsnamen uit Windows kunnen hoofdletters bevatten. Normaliseer
    // de sleutel zodat dezelfde examenbestanden altijd in één bundel vallen.
    return stem.normalize("NFC").toLocaleLowerCase("nl-NL");
  }

  return { importBundleKey };
});
