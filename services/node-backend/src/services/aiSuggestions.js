const DEFAULT_PREFIXES = ['my', 'get', 'try', 'the'];
const DEFAULT_SUFFIXES = ['hub', 'app', 'ly', 'site'];
const DEFAULT_EXTENSIONS = ['.com'];

export function generateAiSuggestions(
  baseWord,
  { maxSuggestions = 10, prefixes = null, suffixes = null, extensions = null } = {}
) {
  if (!baseWord || !String(baseWord).trim()) {
    throw new Error('base_word must be provided');
  }
  const keyword = String(baseWord).trim();
  let prefixList;
  if (prefixes === null) {
    prefixList = DEFAULT_PREFIXES;
  } else if (prefixes.length === 0) {
    prefixList = [''];
  } else {
    prefixList = prefixes;
  }

  let suffixList;
  if (suffixes === null) {
    suffixList = DEFAULT_SUFFIXES;
  } else if (suffixes.length === 0) {
    suffixList = [''];
  } else {
    suffixList = suffixes;
  }

  const extensionList = extensions ?? DEFAULT_EXTENSIONS;
  const normalisedPrefixes = prefixList.length ? prefixList : [''];
  const normalisedSuffixes = suffixList.length ? suffixList : [''];
  const normalisedExtensions = extensionList.length ? extensionList : DEFAULT_EXTENSIONS;

  const results = [];
  let index = 0;
  while (results.length < maxSuggestions) {
    const pre = normalisedPrefixes[index % normalisedPrefixes.length];
    const suf = normalisedSuffixes[index % normalisedSuffixes.length];
    const ext = normalisedExtensions[index % normalisedExtensions.length];
    results.push(`${pre}${keyword}${suf}${ext}`);
    index += 1;
  }
  return results;
}

export default {
  generateAiSuggestions
};
