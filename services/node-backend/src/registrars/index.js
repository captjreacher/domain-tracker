const defaultTemplates = {
  'Default Mock': {
    search_url_template: 'https://api.example.com/search?domain={domain}',
    purchase_url_template: 'https://api.example.com/buy?domain={domain}'
  },
  'GoDaddy': {
    search_url_template: 'https://www.godaddy.com/domainsearch/find?domainToCheck={domain}',
    purchase_url_template: 'https://www.godaddy.com/domainsearch/buy?domainToCheck={domain}'
  }
};

function applyTemplate(template, domain, config = {}) {
  const source = config.search_url_template && template.includes('search')
    ? config.search_url_template
    : config.purchase_url_template && template.includes('buy')
      ? config.purchase_url_template
      : template;
  return source.replace('{domain}', domain);
}

export function getRegistrar(name) {
  const record = defaultTemplates[name] || defaultTemplates['Default Mock'];
  return {
    searchUrl(domain, config = {}) {
      return applyTemplate(record.search_url_template, domain, config);
    },
    purchaseUrl(domain, config = {}) {
      return applyTemplate(record.purchase_url_template, domain, config);
    }
  };
}

export function registerRegistrar(name, templates) {
  defaultTemplates[name] = templates;
}

export default {
  getRegistrar,
  registerRegistrar
};
