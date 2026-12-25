#!/usr/bin/env node
import {
  CLOUDFLARE_MODELS,
  validateCloudflareModelCatalog,
  validateCloudflareModelSchema
} from "./cloudflare-content-review-utils.mjs";

const accountId = process.env.CLOUDFLARE_ACCOUNT_ID || "";
const apiToken = process.env.CLOUDFLARE_API_TOKEN || "";

if (!/^[a-f0-9]{32}$/i.test(accountId)) {
  throw new Error("CLOUDFLARE_ACCOUNT_ID ontbreekt of heeft niet het verwachte account-ID-formaat.");
}
if (!apiToken || apiToken.length < 20) {
  throw new Error("CLOUDFLARE_API_TOKEN ontbreekt.");
}

async function getCloudflareJson(url, label) {
  let response;
  try {
    response = await fetch(url, {
      method: "GET",
      signal: AbortSignal.timeout(20_000),
      headers: { Authorization: "Bearer " + apiToken }
    });
  } catch (error) {
    throw new Error(label + ": netwerkverbinding mislukt (" + error.message + ").");
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error(label + ": Cloudflare gaf geen geldige JSON-response terug (HTTP " + response.status + ").");
  }

  if (!response.ok || payload?.success !== true) {
    const details = (payload?.errors || [])
      .map(item => item?.message)
      .filter(Boolean)
      .join("; ");
    throw new Error(label + ": Cloudflare API-toegang mislukt (HTTP " + response.status + "). " +
      (details || "Controleer token, accountscope en Workers AI-rechten."));
  }
  return payload;
}

async function main() {
  const catalogUrl = new URL(
    "https://api.cloudflare.com/client/v4/accounts/" + accountId + "/ai/models/search"
  );
  catalogUrl.searchParams.set("per_page", "100");
  catalogUrl.searchParams.set("page", "1");
  catalogUrl.searchParams.set("hide_experimental", "true");

  const catalogPayload = await getCloudflareJson(catalogUrl, "Workers AI-modelcatalogus");
  if (!Array.isArray(catalogPayload.result)) {
    throw new Error("Workers AI-modelcatalogus bevat geen model-lijst.");
  }

  const models = validateCloudflareModelCatalog(catalogPayload.result);
  const schemas = [];

  for (const model of models) {
    const schemaUrl = new URL(
      "https://api.cloudflare.com/client/v4/accounts/" + accountId + "/ai/models/schema"
    );
    schemaUrl.searchParams.set("model", model.name);
    const schemaPayload = await getCloudflareJson(schemaUrl, "Modelschema " + model.name);
    schemas.push(validateCloudflareModelSchema(model.name, schemaPayload));
  }

  if (schemas.length !== Object.values(CLOUDFLARE_MODELS).length) {
    throw new Error("Niet alle ingestelde Workers AI-modellen zijn gecontroleerd.");
  }

  console.log("Cloudflare ↔ GitHub Actions verbinding geslaagd.");
  console.log("Alleen-lezen controles: modelcatalogus, tokenprijzen, vision, chat-, image_url-, JSON- en usage-schema's.");
  console.log("Gecontroleerde modellen:");
  for (const model of models) {
    console.log("- " + model.name + ": input " + model.neuronRates.input +
      " en output " + model.neuronRates.output + " Neurons per miljoen tokens.");
  }
  console.log("Er zijn geen modelinferentieaanroepen, Worker-deployments of opslagacties uitgevoerd.");
}

main().catch(error => {
  console.error("Cloudflare-verbindingstest mislukt: " + error.message);
  process.exitCode = 1;
});
