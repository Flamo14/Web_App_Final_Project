from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class NorwayStaticViewsSitemap(Sitemap):
    """
    Generates sitemap.xml entries for all public-facing pages of the
    Norway Travel Agency portal to satisfy SEO optimization requirements.
    """
    priority = 0.9
    changefreq = "weekly"

    def items(self):
        return ["tours:home", "tours:reservation", "tours:about", "tours:reviews"]

    def location(self, item):
        return reverse(item)
