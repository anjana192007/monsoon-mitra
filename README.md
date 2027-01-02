# Monsoon Mitra: Community Voice Reporter

Report local problems such as fallen trees, waterlogging, damaged roads and blocked drains.

**Status:** in development. The typed chat saves reports and shows them on a map. Phone calls are not connected yet.
The map currently covers Thiruvalla, Kavumbhagom and Peringara, with approximate locations.

## How to run
1. Install Python, then run `pip install google-genai`
2. Set your key (Windows): `set GEMINI_API_KEY=your-key`
3. Chat with the agent: `python agent.py`
4. Create the map: `python map.py`
5. Run `python -m http.server 8000 --bind 127.0.0.1` and open `http://localhost:8000/map.html`

This is a prototype, not an emergency service. In an emergency, call 112.
