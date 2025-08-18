from .utils import simple_mock_domain_check


def check(domain_name, config, expired=False, pending_delete=False):
    """Mock GoDaddy registrar using simple mock check."""
    return simple_mock_domain_check(domain_name, expired=expired, pending_delete=pending_delete)


def search_url(domain_name, config):
    template = config.get(
        "search_url_template",
        "https://www.godaddy.com/domainsearch/find?domainToCheck={domain}")
    return template.format(domain=domain_name)


def purchase_url(domain_name, config):
    template = config.get(
        "purchase_url_template",
        "https://www.godaddy.com/domainsearch/buy?domainToCheck={domain}")
    return template.format(domain=domain_name)
