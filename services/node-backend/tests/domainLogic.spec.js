import { jest } from '@jest/globals';
import { buildServer } from '../src/server.js';
import * as domainLogic from '../src/services/domainLogic.js';

const summaryLabels = new Set(['keyword_group_summary', 'system_limit', 'stopped']);

function extractDomains(results) {
  return results
    .filter((entry) => !summaryLabels.has(entry[0]))
    .map((entry) => entry[0]);
}

describe('domain logic helpers', () => {
  afterEach(() => {
    jest.restoreAllMocks();
  });

  test('expand prefixes and suffixes handle wildcards', () => {
    const prefixes = domainLogic.expandPrefixes('pre*,x');
    expect(prefixes).toEqual(expect.arrayContaining(['prein', 'prea', 'x']));
    expect(prefixes).not.toContain('pre*');

    const suffixes = domainLogic.expandSuffixes('suf*,y');
    expect(suffixes).toEqual(expect.arrayContaining(['sufly', 'sufa', 'y']));
    expect(suffixes).not.toContain('suf*');
  });

  test('buildDomain combines parts correctly', () => {
    expect(domainLogic.buildDomain('pre', 'core', 'suf', 'com', '-', '-')).toBe('pre-core-suf.com');
    expect(domainLogic.buildDomain('', 'core', '', 'com', '-', '-')).toBe('core.com');
  });

  test('checkAvailability integrates mock status', () => {
    const result = domainLogic.checkAvailability({
      domain: 'test.com',
      registrarChoice: 'Default Mock',
      expired: false,
      pendingDelete: false,
      minPrice: 0,
      maxPrice: 100,
      config: {},
      canUseLiveCheck: false,
      ncAffiliateId: '',
      simpleMock: () => [true, 'Available (Mock)', 10]
    });
    expect(result).not.toBeNull();
    const [domain, available, status] = result;
    expect(domain).toBe('test.com');
    expect(available).toBe(true);
    expect(status).toContain('Available');
  });

  test('basic generation yields expected domains', () => {
    const results = Array.from(
      domainLogic.checkDomain({
        prefixes: 'pre',
        baseKeyword: 'example',
        suffixes: 'suf',
        extensions: 'com,net',
        config: { user_preferences: { demo_account: false } },
        simpleMock: () => [true, 'Available (Mock)', 10]
      })
    );
    expect(extractDomains(results).sort()).toEqual(['preexamplesuf.com', 'preexamplesuf.net']);
  });

  test('empty inputs use defaults', () => {
    const config = { user_preferences: { demo_account: false } };
    const single = Array.from(
      domainLogic.checkDomain({
        prefixes: '',
        baseKeyword: 'test',
        suffixes: '',
        extensions: 'org',
        config,
        simpleMock: () => [true, 'Available (Mock)', 10]
      })
    );
    const defaults = Array.from(
      domainLogic.checkDomain({
        prefixes: '',
        baseKeyword: 'test',
        suffixes: '',
        extensions: '',
        config,
        simpleMock: () => [true, 'Available (Mock)', 10]
      })
    );
    expect(extractDomains(single)).toEqual(['test.org']);
    expect(extractDomains(defaults).sort()).toEqual(['test.com', 'test.net', 'test.org']);
  });

  test('max_available_to_find stops after target', () => {
    const results = Array.from(
      domainLogic.checkDomain({
        prefixes: '',
        baseKeyword: 'limit',
        suffixes: '',
        extensions: 'com,net,org,dev,io,ai,co,uk',
        maxAvailableToFind: 3,
        config: { user_preferences: { demo_account: false } },
        simpleMock: () => [true, 'Available (Mock)', 10]
      })
    );
    const availableDomains = extractDomains(results);
    expect(availableDomains).toHaveLength(3);
  });

  test('system limit entry emitted', () => {
    const prefixes = Array.from({ length: 20 }, (_, idx) => `p${idx}`).join(',');
    const suffixes = Array.from({ length: 10 }, (_, idx) => `s${idx}`).join(',');
    const results = Array.from(
      domainLogic.checkDomain({
        prefixes,
        baseKeyword: 'syslimit',
        suffixes,
        extensions: 'com,net,org,io,ai,dev',
        config: { user_preferences: { demo_account: false } },
        simpleMock: () => [false, 'Taken (Mock)', 10]
      })
    );
    const hasLimit = results.some((entry) => entry[0] === 'system_limit');
    expect(hasLimit).toBe(true);
  });

  test('stop signal halts generation', () => {
    const stopSignal = { aborted: true };
    const results = Array.from(
      domainLogic.checkDomain({
        prefixes: 'a,b,c',
        baseKeyword: 'stopped',
        suffixes: 'x,y,z',
        extensions: 'com,net',
        config: { user_preferences: { demo_account: false } },
        stopSignal,
        simpleMock: () => [true, 'Available (Mock)', 10]
      })
    );
    const hasStop = results.some((entry) => entry[0] === 'stopped');
    expect(hasStop).toBe(true);
  });

  test('affiliate URLs include id for Namecheap', () => {
    const liveChecker = () => ({ available: true, status: 'Available', price: 10 });
    const config = {
      user_preferences: {
        demo_account: false,
        namecheap_api_username: 'user',
        namecheap_api_key: 'key',
        namecheap_client_ip: '1.1.1.1',
        namecheap_affiliate_id: 'aff'
      },
      registrars: [
        {
          name: 'Namecheap API',
          search_url_template:
            'https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}',
          purchase_url_template:
            'https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}&action=addtocart'
        }
      ]
    };
    const results = Array.from(
      domainLogic.checkDomain({
        prefixes: '',
        baseKeyword: 'affiliate',
        suffixes: '',
        extensions: 'com',
        registrarChoice: 'Namecheap API',
        config,
        liveChecker
      })
    );
    const entry = results.find((item) => item[0] === 'affiliate.com');
    expect(entry).toBeDefined();
    const [, available, , , buyUrl] = entry;
    expect(available).toBe(true);
    expect(buyUrl).toContain('affid=aff');
    expect(buyUrl).toContain('action=addtocart');
  });

  test('Fastify route mirrors checkDomain output', async () => {
    const server = buildServer();
    jest.spyOn(Math, 'random').mockReturnValue(0);
    const response = await server.inject({
      method: 'POST',
      url: '/domains/check',
      payload: {
        prefixes: 'pre',
        baseKeyword: 'example',
        suffixes: 'suf',
        extensions: 'com,net',
        config: { user_preferences: { demo_account: false } }
      }
    });
    await server.close();
    expect(response.statusCode).toBe(200);
    const body = response.json();
    expect(extractDomains(body.results).sort()).toEqual(['preexamplesuf.com', 'preexamplesuf.net']);
  });
});
