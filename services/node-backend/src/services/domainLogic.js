import { getRegistrar } from '../registrars/index.js';

export const PREFIX_WILDCARD_COMMON_STRINGS = [
  'in', 'my', 'ex', 'go', 'be', 'pro', 'co', 're', 'un', 'de', 'ai', 'up', 'on', 'we', 'me', 'us', 'our',
  'top', 'new', 'best', 'get', 'hot', 'max', 'digi', 'tech', 'data', 'info', 'web', 'net', 'org', 'app'
];

export const PREFIX_WILDCARD_SINGLE_CHARS = ['a', 'i', 'o', 'u', 'x', 'z', 'e', 'c', 's', 'd', 'm', 'p', 'g'];

export const SUFFIX_WILDCARD_COMMON_STRINGS = [
  'ly', 'er', 'io', 'app', 'net', 'com', 'zen', 'box', 'hub', 'lab', 'ify', 'ity', 'est', 'ist', 'ful',
  'ble', 'ing', 'tic', 'cal', 'now', 'me', 'go', 'do', 'buy', 'art', 'dev', 'digital', 'live', 'pro',
  'guru', 'global', 'guide', 'tech', 'data', 'zone', 'spot', 'link', 'pad', 'site', 'store', 'shop'
];

export const SUFFIX_WILDCARD_SINGLE_CHARS = ['s', 'r', 'd', 'l', 'y', 'z', 'x', 'c', 'k', 'e', 'a', 'o', 'u', 'p', 'm', 'g'];

export const SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP = 1000;

export const MAX_SMART_KEYWORD_VARIATIONS = 10;

export const COMMON_WILDCARD_WORDS = [
  'app', 'site', 'store', 'shop', 'online', 'best', 'top', 'new', 'my', 'get',
  'co', 'io', 'ly', 'tech', 'tv', 'web', 'net', 'org', 'art', 'buy',
  'club', 'dev', 'digital', 'live', 'pro', 'guru', 'global', 'guide'
];

export function generateSmartKeywordVariations(baseKeyword) {
  if (typeof baseKeyword !== 'string') {
    return [];
  }
  const trimmed = baseKeyword.trim();
  return trimmed ? [trimmed] : [];
}

function normaliseList(items) {
  if (typeof items === 'string') {
    return items.split(',').map((item) => item.trim());
  }
  if (!items) {
    return [];
  }
  return Array.from(items, (item) => String(item).trim());
}

export function expandPrefixes(prefixes) {
  const items = normaliseList(prefixes);
  const expanded = new Set();
  let includeBlank = false;
  for (const prefix of items) {
    if (!prefix) {
      includeBlank = true;
      continue;
    }
    if (prefix.includes('*')) {
      const starIndex = prefix.indexOf('*');
      const before = prefix.slice(0, starIndex);
      const after = prefix.slice(starIndex + 1);
      for (const common of PREFIX_WILDCARD_COMMON_STRINGS) {
        expanded.add(`${before}${common}${after}`);
      }
      for (const char of PREFIX_WILDCARD_SINGLE_CHARS) {
        expanded.add(`${before}${char}${after}`);
      }
    } else {
      expanded.add(prefix);
    }
  }
  if (includeBlank || expanded.size === 0) {
    expanded.add('');
  }
  return Array.from(expanded);
}

export function expandSuffixes(suffixes) {
  const items = normaliseList(suffixes);
  const expanded = new Set();
  let includeBlank = false;
  for (const suffix of items) {
    if (!suffix) {
      includeBlank = true;
      continue;
    }
    if (suffix.includes('*')) {
      const starIndex = suffix.indexOf('*');
      const before = suffix.slice(0, starIndex);
      const after = suffix.slice(starIndex + 1);
      for (const common of SUFFIX_WILDCARD_COMMON_STRINGS) {
        expanded.add(`${before}${common}${after}`);
      }
      for (const char of SUFFIX_WILDCARD_SINGLE_CHARS) {
        expanded.add(`${before}${char}${after}`);
      }
    } else {
      expanded.add(suffix);
    }
  }
  if (includeBlank || expanded.size === 0) {
    expanded.add('');
  }
  return Array.from(expanded);
}

export function buildDomain(prefix, base, suffix, ext, beforeJoiner = '', afterJoiner = '') {
  const pieces = [];
  if (prefix) {
    pieces.push(prefix);
  }
  if (base && beforeJoiner && !String(prefix).endsWith(beforeJoiner)) {
    pieces.push(beforeJoiner);
  }
  pieces.push(base);
  if (base && afterJoiner && !String(suffix).startsWith(afterJoiner)) {
    pieces.push(afterJoiner);
  }
  if (suffix) {
    pieces.push(suffix);
  }
  let nameCore = pieces.join('');
  if (['-', '_'].includes(beforeJoiner) || ['-', '_'].includes(afterJoiner)) {
    const char = beforeJoiner === '-' || afterJoiner === '-' ? '-' : '_';
    const re = new RegExp(`${char}{2,}`, 'g');
    nameCore = nameCore.replace(re, char);
  }
  if (!prefix && beforeJoiner && nameCore.startsWith(beforeJoiner) && !String(base).startsWith(beforeJoiner)) {
    nameCore = nameCore.slice(beforeJoiner.length);
  }
  if (!suffix && afterJoiner && nameCore.endsWith(afterJoiner) && !String(base).endsWith(afterJoiner)) {
    nameCore = nameCore.slice(0, -afterJoiner.length);
  }
  if (nameCore === beforeJoiner || nameCore === afterJoiner) {
    nameCore = '';
  }
  if (!nameCore || nameCore.includes('*')) {
    return null;
  }
  let domain = `${nameCore}.${ext}`;
  if (ext.startsWith('.') && !nameCore.endsWith(ext.slice(1))) {
    domain = `${nameCore}${ext}`;
  }
  return domain;
}

export function simpleMockDomainCheck(domainName, { expired = false, pendingDelete = false } = {}) {
  const price = Number((Math.random() * 95 + 5).toFixed(2));
  let status = 'Taken (Mock)';
  if (expired) {
    status = 'Expired (Mock)';
  } else if (pendingDelete) {
    status = 'Pending Delete (Mock)';
  }
  const taken = domainName.includes('taken') || domainName.includes('error') || Math.random() < 0.25;
  if (taken) {
    return [false, status, price];
  }
  return [true, 'Available (Mock)', price];
}

export function isDomainAvailable() {
  return { available: false, status: 'Unavailable', price: null };
}

function shouldStop(stopSignal) {
  if (!stopSignal) {
    return false;
  }
  if (typeof stopSignal === 'function') {
    return Boolean(stopSignal());
  }
  if (typeof stopSignal === 'object') {
    if (typeof stopSignal.isSet === 'function') {
      return stopSignal.isSet();
    }
    if (typeof stopSignal.aborted === 'boolean') {
      return stopSignal.aborted;
    }
  }
  return false;
}

export function checkAvailability({
  domain,
  registrarChoice,
  expired,
  pendingDelete,
  minPrice,
  maxPrice,
  config,
  canUseLiveCheck,
  ncAffiliateId,
  simpleMock = simpleMockDomainCheck,
  liveChecker = isDomainAvailable
}) {
  let isAvailable;
  let status;
  let price;
  if (canUseLiveCheck) {
    const liveResult = liveChecker(domain);
    isAvailable = Boolean(liveResult.available);
    status = liveResult.status || '';
    price = liveResult.price;
  } else {
    const [available, mockStatus, mockPrice] = simpleMock(domain, { expired, pendingDelete });
    isAvailable = available;
    price = mockPrice;
    const fallbackNote = registrarChoice === 'Namecheap API'
      ? 'Error: Namecheap API selected but credentials missing or incomplete. Using Mock.'
      : '';
    status = fallbackNote ? `${mockStatus} (Fallback from: ${fallbackNote})` : `${mockStatus} (${registrarChoice})`;
  }

  if (price !== null && price !== undefined) {
    if (price < minPrice || price > maxPrice) {
      return null;
    }
  }

  let searchUrl = '';
  let buyUrl = '';
  if (isAvailable) {
    if (registrarChoice === 'Namecheap API' && ncAffiliateId) {
      searchUrl = `https://www.namecheap.com/domains/registration/results.aspx?domain=${domain}&affid=${ncAffiliateId}`;
      buyUrl = `${searchUrl}&action=addtocart`;
    } else if (registrarChoice) {
      const registrarConfig = config?.registrars?.find((item) => item.name === registrarChoice) || {};
      const registrar = getRegistrar(registrarChoice);
      try {
        searchUrl = registrar.searchUrl(domain, registrarConfig);
        buyUrl = registrar.purchaseUrl(domain, registrarConfig);
      } catch (error) {
        searchUrl = '';
        buyUrl = '';
      }
    }
  }

  const priceText = price == null
    ? 'Price: check registrar'
    : canUseLiveCheck
      ? `Price: $${price.toFixed(2)}`
      : `Price: $${price.toFixed(2)} (simulated)`;

  return [domain, isAvailable, `${status} - ${priceText}`, searchUrl, buyUrl];
}

export function* checkDomain({
  prefixes = '',
  baseKeyword = '',
  suffixes = '',
  extensions = '',
  maxAvailableToFind = 0,
  registrarChoice = 'Default Mock',
  config = {},
  stopSignal = null,
  joinerChar = 'n/a',
  joinerBeforeKw = 0,
  joinerAfterKw = 0,
  joinerBothKw = 0,
  excludeNumbers = false,
  maxChars = 0,
  minPrice = 0,
  maxPrice = 100,
  expired = false,
  pendingDelete = false,
  simpleMock = simpleMockDomainCheck,
  liveChecker = isDomainAvailable
} = {}) {
  if (!baseKeyword || !baseKeyword.trim()) {
    return;
  }

  const userPrefs = config?.user_preferences ?? {};
  const ncApiUser = userPrefs.namecheap_api_username || '';
  const ncApiKey = userPrefs.namecheap_api_key || '';
  const ncClientIp = userPrefs.namecheap_client_ip || '';
  const ncAffiliateId = userPrefs.namecheap_affiliate_id || '';
  const isDemoMode = Boolean(userPrefs.demo_account);

  let effectiveRegistrar = registrarChoice;
  if (isDemoMode) {
    effectiveRegistrar = 'Default Mock';
  }

  const canUseLiveCheck = Boolean(ncApiUser && ncApiKey && ncClientIp && effectiveRegistrar === 'Namecheap API');

  const keywordsToProcess = generateSmartKeywordVariations(baseKeyword);
  const parsedPrefixes = expandPrefixes(prefixes);
  const parsedSuffixes = expandSuffixes(suffixes);
  const parsedExtensions = normaliseList(extensions).filter(Boolean);
  const extensionsToUse = parsedExtensions.length > 0 ? parsedExtensions : ['com', 'net', 'org'];

  let availableFoundCount = 0;
  let variationsCheckedCount = 0;

  let beforeJoiner = '';
  let afterJoiner = '';
  if (joinerChar && joinerChar !== 'n/a' && joinerChar.trim()) {
    const valid = joinerChar.trim();
    if (joinerBothKw === 1) {
      beforeJoiner = valid;
      afterJoiner = valid;
    } else {
      if (joinerBeforeKw === 1) {
        beforeJoiner = valid;
      }
      if (joinerAfterKw === 1) {
        afterJoiner = valid;
      }
    }
  }

  for (const keyword of keywordsToProcess) {
    if (keyword.includes('*')) {
      continue;
    }
    if (shouldStop(stopSignal)) {
      yield ['stopped', null, 'Domain checking was stopped by the user.'];
      return;
    }
    for (const prefix of parsedPrefixes) {
      if (shouldStop(stopSignal)) {
        yield ['stopped', null, 'Domain checking was stopped by the user.'];
        return;
      }
      for (const suffix of parsedSuffixes) {
        if (shouldStop(stopSignal)) {
          yield ['stopped', null, 'Domain checking was stopped by the user.'];
          return;
        }
        for (const ext of extensionsToUse) {
          if (shouldStop(stopSignal)) {
            yield ['stopped', null, 'Domain checking was stopped by the user.'];
            return;
          }
          if (variationsCheckedCount >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP) {
            yield [
              'system_limit',
              keyword,
              `Checked ${variationsCheckedCount} variations for the keyword group starting with '${keyword}'. System limit reached.`,
            ];
            yield [
              'keyword_group_summary',
              keyword,
              { total_checked: variationsCheckedCount, available_found: availableFoundCount }
            ];
            return;
          }
          const domainToCheck = buildDomain(prefix, keyword, suffix, ext, beforeJoiner, afterJoiner);
          if (!domainToCheck) {
            continue;
          }
          const nameCore = domainToCheck.split('.')[0];
          if (excludeNumbers && /\d/.test(domainToCheck)) {
            continue;
          }
          if (maxChars > 0 && nameCore.length > maxChars) {
            continue;
          }
          variationsCheckedCount += 1;
          const result = checkAvailability({
            domain: domainToCheck,
            registrarChoice: effectiveRegistrar,
            expired,
            pendingDelete,
            minPrice,
            maxPrice,
            config,
            canUseLiveCheck,
            ncAffiliateId,
            simpleMock,
            liveChecker
          });
          if (!result) {
            continue;
          }
          const [domainChecked, isAvail, statusMsg, searchUrl, buyUrl] = result;
          if (isAvail) {
            availableFoundCount += 1;
            yield [domainChecked, true, statusMsg, searchUrl, buyUrl];
            if (maxAvailableToFind > 0 && availableFoundCount >= maxAvailableToFind) {
              yield [
                'keyword_group_summary',
                keyword,
                { total_checked: variationsCheckedCount, available_found: availableFoundCount }
              ];
              return;
            }
          } else {
            yield [domainChecked, false, statusMsg, '', ''];
          }
        }
      }
    }
  }
  const keyword = keywordsToProcess[0] ?? baseKeyword.trim();
  yield [
    'keyword_group_summary',
    keyword,
    { total_checked: variationsCheckedCount, available_found: availableFoundCount }
  ];
}

export default {
  expandPrefixes,
  expandSuffixes,
  buildDomain,
  checkAvailability,
  checkDomain,
  simpleMockDomainCheck,
  isDomainAvailable,
  generateSmartKeywordVariations,
  SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP
};
