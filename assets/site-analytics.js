// Usage-event collection is intentionally disabled in this preview.
// The public browser role has no INSERT privilege on site_usage_events.
// Do not grant public writes until purpose, legal basis, retention and abuse
// controls have been confirmed. Historical events remain available to admins.
import("./problem-reports.js").catch(error =>
  console.warn("BioScope-meldfunctie kon niet worden geladen:", error)
);
