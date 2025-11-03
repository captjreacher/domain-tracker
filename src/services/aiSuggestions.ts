import OpenAI from "openai";

const DEFAULT_PREFIXES = ["my", "get", "try", "the"];
const DEFAULT_SUFFIXES = ["hub", "app", "ly", "site"];
const DEFAULT_EXTENSIONS = [".com"];

const DEFAULT_SYNONYM_MAP: Record<string, string[]> = {
  vibe: ["mood", "energy", "groove", "feel"],
  shop: ["store", "market", "boutique", "emporium"],
  tech: ["technology", "digital", "compute", "dev"],
  data: ["analytics", "insights", "info", "stats"],
  health: ["wellness", "fitness", "vital", "care"],
  learn: ["study", "teach", "academy", "educate"],
  build: ["create", "craft", "forge", "make"],
  cloud: ["sky", "host", "stack", "virtual"],
  ai: ["automation", "intelligence", "ml", "neural"],
  auto: ["drive", "motor", "car", "vehicle"],
};

let cachedOpenAI: OpenAI | null | undefined;

function getOpenAIClient(): OpenAI | null {
  if (cachedOpenAI !== undefined) {
    return cachedOpenAI;
  }

  const apiKey = process.env.OPENAI_API_KEY;
  if (!apiKey) {
    cachedOpenAI = null;
    return cachedOpenAI;
  }

  try {
    cachedOpenAI = new OpenAI({ apiKey });
  } catch (error) {
    cachedOpenAI = null;
  }

  return cachedOpenAI;
}

async function _call_openai(prompt: string, max_items: number): Promise<string[]> {
  const client = getOpenAIClient();
  if (!client) {
    return [];
  }

  try {
    const response = await client.chat.completions.create({
      model: "gpt-3.5-turbo",
      messages: [{ role: "user", content: prompt }],
      max_tokens: 100,
      n: 1,
    });
    const text = response.choices?.[0]?.message?.content ?? "";
    const items = text
      .split(/\r?\n/)
      .map((line: string) => line.trim())
      .filter(Boolean);
    return items.slice(0, max_items);
  } catch (error) {
    return [];
  }
}

function _normalise_items(items: Iterable<string>, max_items: number): string[] {
  const seen = new Set<string>();
  const normalised: string[] = [];
  for (const raw of items) {
    const item = raw.trim();
    if (!item) {
      continue;
    }
    const lowered = item.toLowerCase();
    if (seen.has(lowered)) {
      continue;
    }
    seen.add(lowered);
    normalised.push(item);
    if (normalised.length >= max_items) {
      break;
    }
  }
  return normalised;
}

function _fallback_synonyms(keyword: string, max_items: number): string[] {
  const base = keyword.trim();
  if (!base) {
    return [];
  }
  const lower = base.toLowerCase();
  const synonyms: string[] = [];
  if (lower in DEFAULT_SYNONYM_MAP) {
    synonyms.push(...DEFAULT_SYNONYM_MAP[lower]);
  }
  if (base.length > 3) {
    synonyms.push(`${base}ly`);
    synonyms.push(`${base}ist`);
  }
  if (!base.endsWith("s")) {
    synonyms.push(`${base}s`);
  } else {
    synonyms.push(base.replace(/s+$/i, ""));
  }
  return _normalise_items(synonyms, max_items);
}

export async function suggest_prefixes(keyword: string, max_items = 5): Promise<string[]> {
  const prompt =
    "Suggest short, brandable prefixes (1-8 characters) to combine with the " +
    `domain keyword '${keyword}'. Return one idea per line without numbering.`;
  let prefixes = await _call_openai(prompt, max_items);
  if (!prefixes.length) {
    prefixes = DEFAULT_PREFIXES;
  }
  return _normalise_items(prefixes, max_items);
}

export async function suggest_suffixes(keyword: string, max_items = 5): Promise<string[]> {
  const prompt =
    "Suggest short, brandable suffixes (1-8 characters) to combine with the " +
    `domain keyword '${keyword}'. Return one idea per line without numbering.`;
  let suffixes = await _call_openai(prompt, max_items);
  if (!suffixes.length) {
    suffixes = DEFAULT_SUFFIXES;
  }
  return _normalise_items(suffixes, max_items);
}

export async function suggest_keyword_synonyms(keyword: string, max_items = 5): Promise<string[]> {
  const prompt =
    "Provide alternative short keywords or synonyms that could replace the " +
    `domain keyword '${keyword}'. Return one word or short phrase per line without numbering.`;
  let suggestions = await _call_openai(prompt, max_items);
  if (!suggestions.length) {
    suggestions = _fallback_synonyms(keyword, max_items);
  }
  return _normalise_items(suggestions, max_items);
}

export async function generate_ai_suggestions(
  base_word: string,
  max_suggestions = 10,
  prefixes: string[] | null = null,
  suffixes: string[] | null = null,
  extensions: string[] | null = null,
): Promise<string[]> {
  if (!base_word || !base_word.trim()) {
    throw new Error("base_word must be provided");
  }

  base_word = base_word.trim();

  if (prefixes === null) {
    const prompt = `Suggest short prefixes to pair with the word '${base_word}'.`;
    prefixes = await _call_openai(prompt, max_suggestions);
    if (!prefixes.length) {
      prefixes = [...DEFAULT_PREFIXES];
    }
  } else if (prefixes.length === 0) {
    prefixes = [""];
  }

  if (suffixes === null) {
    const prompt = `Suggest short suffixes to pair with the word '${base_word}'.`;
    suffixes = await _call_openai(prompt, max_suggestions);
    if (!suffixes.length) {
      suffixes = [...DEFAULT_SUFFIXES];
    }
  } else if (suffixes.length === 0) {
    suffixes = [""];
  }

  const finalExtensions = extensions && extensions.length ? extensions : DEFAULT_EXTENSIONS;

  const suggestions: string[] = [];
  for (let i = 0; i < max_suggestions; i += 1) {
    const pre = prefixes[i % prefixes.length];
    const suf = suffixes[i % suffixes.length];
    const ext = finalExtensions[i % finalExtensions.length];
    suggestions.push(`${pre}${base_word}${suf}${ext}`);
  }

  return suggestions;
}

export const __private__ = {
  _call_openai,
  _normalise_items,
  _fallback_synonyms,
};
