
links = ['https://news.google.com/rss/articles/CBMipAJBVV95cUxPMXdMZmFuX0pMdEZKbVp3aEx4Q05QRndSbmlReXRZYVVRZFFFVGZwZzZ1Yl9ELXV4ZUR4MlF0S25sZzgtSm9jTTZJazZqMzZrc3BJZHRLLWd2SEhnY1dLWlRWSFpoVlcxT3NRbnFDaEoweDFPZGtFLVE5TUlTOXctbTlsbTcyaU8tX2hqRWRNNDdzMExQdFVFN3IwUENfTHBEcWZKS19UQWxZZkpySER3OWxibTd4LVhZMFBEWXJHY1ZEOUM0ZUp1ekVmM1JPc3BEc1cwZHE5RzVkZUs3STJZVFN2NUNUUk1LYmRia05nNkI4eVBaRC1BQnhabXNtcmVoVy1aaS1uVi1QZVpBQWJ3VDRrS001WDE0VkJvNEZXYU5OdHRQ?oc=5', 'https://news.google.com/rss/articles/CBMidkFVX3lxTE1abU9sRjhCM0dPMEhTYmViMkpJX1ZuTVZHVk96c055Tk5oNVUtMTJhYXJpdnB6ODlydURRWEFYQnpkNnRJMkV6bmIyYVRKOFZFazN0cm9STzIzUGRmcjE1eHZBdEpvazgzYW5wVHBzeV9xMkQ5V1E?oc=5', 'https://news.google.com/rss/articles/CBMihAFBVV95cUxNTE9TaWYwXzdNUXVja0ZnLWZsVnIwQWVfWDlWUE02S0VoUE5SaDdlSEJiLWtnd3JtUFpuN0tPN1dGSnJsdEJSQXNhV3hYZlQ1NVhPYU1GSHRMNzV6d2tpNmxXeG1mb3dCLUE3dVJzUnZhbU9pSnBlZElGckh2YVYxV0Nlc04?oc=5']
import googlenewsdecoder, traceback
print("version", getattr(googlenewsdecoder, "__version__", "?"))
from googlenewsdecoder import gnewsdecoder
for l in links:
    try:
        print("DEC", gnewsdecoder(l, interval=1))
    except Exception as e:
        print("DEC-ERR", repr(e)[:300])
