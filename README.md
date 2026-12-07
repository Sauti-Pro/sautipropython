# Sauti Pro for Python

Send SMS, WhatsApp and one-time codes from Python 3.8 or newer. No dependencies.

```bash
pip install sautipro
```

Get an API key from **Developers > API keys** in your Sauti Pro portal.

```python
from sautipro import SautiPro, SautiProError

sp = SautiPro("SP-your-key")

sp.sms("254712345678", "Your order has shipped", sender_id="ACMEFOODS")
sp.whatsapp("SP_WP_7K2M", "254712345678", "Hello from Acme Foods")
sp.notify("254712345678", "Your appointment is at 10am")  # WhatsApp, else SMS
```

## One-time codes

```python
otp = sp.send_otp("254712345678", channel="auto")
# later, when the user types the code
if sp.check_otp(otp["otp_id"], code):
    ...  # verified
```

## Send later, or price it first

```python
sp.sms("254712345678", "Happy holidays!", send_at="2026-12-24T09:00:00+03:00")
sp.sms("254712345678", "Test", dry_run=True)  # price and checks, nothing sent
sp.scheduled()
sp.cancel_scheduled("SCH01J...")
```

## Errors

```python
try:
    sp.sms(to, text)
except SautiProError as e:
    print(e.code, e.http_status, e.retry_after)  # e.g. insufficient_balance, 402, None
```

## Everything else

Any endpoint in the API reference works through `sp.get()` and `sp.post()`.

If your provider gave you their own address: `SautiPro(key, base_url="https://their-domain")`.

Full reference: https://www.sautipro.co.ke/developers
