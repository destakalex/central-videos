# Central Videos server

Publica vídeos no YouTube (canal do proprietário) via YouTube Data API v3.
Deploy no Render (plano free) a partir deste repositório.

Variáveis de ambiente (só no painel do Render, nunca no código):
- MCP_API_KEY (gerada pelo Render)
- GOOGLE_CLIENT_ID
- GOOGLE_CLIENT_SECRET
- GOOGLE_REFRESH_TOKEN

Endpoints:
- GET /health — público
- GET /channel — Bearer MCP_API_KEY
- POST /upload — Bearer MCP_API_KEY, JSON {title, description, privacy, video_url ou video_base64}
