# Founder master key — your hand only, Josue
Your master key proves founder authorization. Nobody generates it for you.
When ready, on your own machine: run a local Ed25519 keygen, keep the
private key in your password manager (never chat/repo), and give Muse
only the PUBLIC key. Muse pins it in trusted_keys.json by reviewed PR.
Until then the founder anchor stays UNISSUED and register_live fails closed.
