import requests

url = "http://localhost/api/manufacturers"

payload = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<prestashop xmlns:xlink=\"http://www.w3.org/1999/xlink\">\n    <manufacturer>\n        <name>ACMEManufacturer</name>\n    </manufacturer>\n</prestashop>"
headers = {
  'Content-Type': 'application/xml',
  'Output-Format': 'JSON',
  'Authorization': 'Basic Rkd5ZERZZzdmUExva2VyOGQ0WkNuVDJWM2ljeGdhWTI6',
  'Cookie': 'PrestaShop-cefe2341fe3f02186607e1f7fec3cfb5=def5020094578519642ac66687497cbee84849c75bb1e7b42a07a4b92e34a827850cfb6e4a2299c244f27ff715e6f70e1a70133cfa468600ccfe7fa0ff80efdae47f801df2f8264b2ccaf5718bcad44a1c3509a3c74c844148c3e250ca8a8366d5c379757a5df7d91afef5a2c04a4706849ed94280e0bb73e713414dd77f050644abd76bf08c0a6349f87477628aef8fa56bf3bbb509504ae8df3e3482883ba23e93d2eb381572033c8a5577c1a09c70ba5fc9d13f0b61c8bbc6eb646fbbba86c9a8f3d415a1866e5452c5f3f96372384940bd41576daded0e; ajs_anonymous_id=05e099d4-5622-4beb-b141-c4e354f9a296'
}

response = requests.request("POST", url, headers=headers, data=payload)

print(response.text)
