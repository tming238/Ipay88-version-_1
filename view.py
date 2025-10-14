import html
import json


class Ipay88View:
    # ---------------------------------------------------------------
    # payment request html post
    # ---------------------------------------------------------------
    def render_redirect_page(self, entry_url, fields):
        inputs = "\n".join(
            f'<input type="hidden" name="{html.escape(name)}" value="{html.escape(value)}"/>'
            for name, value in fields.items()
        )
        
        return f"""<!doctype html>
        <html>
        <head><meta charset="utf-8"><title>Redirecting to iPay88...</title></head>
        <body>
            <p>Redirecting to iPay88 payment page — if not redirected, click Proceed.</p>
            <form id="ipay_form" method="post" action="{html.escape(entry_url)}">
                {inputs}
                <noscript><input type="submit" value="Proceed with Payment"/></noscript>
            </form>
            <script>document.getElementById('ipay_form').submit();</script>
        </body>
        </html>
        """
    
    # ---------------------------------------------------------------
    # fail payment response html post
    # ---------------------------------------------------------------   
    def render_response_page(self, result):
        return f"""<!doctype html>
        <html>
        <head><meta charset="utf-8"><title>Payment Response</title></head>
        <body>
            <h2>iPay88 Payment Response Received</h2>
            <pre>{html.escape(json.dumps(result, indent=2))}</pre>
        </body>
        </html>
        """