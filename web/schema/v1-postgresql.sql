-- Machart statement in PostgreSQL 18+ (12+ if variant 3 uses STORED instead of VIRTUAL) (https://machar.at/spec.html)
-- CC BY 4.0, credit "Machart (machar.at)"

-- 1. Only the code. The CHECK tests the format; store codes as the generator and the API write them.
CREATE TABLE machart_code (
  machart text NOT NULL CHECK (machart ~ '^v1-a[0-3]{4}-d1?[0-9a-f]-m[01]$')
);

-- 2. Separate columns (to query, e.g. all texts with content 3); the code is computed.
CREATE TABLE machart_statement (
  idea     smallint NOT NULL CHECK (idea BETWEEN 0 AND 3),      -- 0 myself, 1 discussed with AI,
  research smallint NOT NULL CHECK (research BETWEEN 0 AND 3),  -- 2 together with AI, 3 by AI
  content  smallint NOT NULL CHECK (content BETWEEN 0 AND 3),
  polish   smallint NOT NULL CHECK (polish BETWEEN 0 AND 3),
  details  smallint NOT NULL DEFAULT 0 CHECK (details BETWEEN 0 AND 31),  -- 1 text, 2 images, 4 code, 8 audio, 16 translation
  own_view boolean  NOT NULL,                                             -- true: speaks for me (m1)
  code text GENERATED ALWAYS AS ('v1-a' || idea::text || research::text || content::text || polish::text
    || '-d' || to_hex(details::int) || '-m' || own_view::int::text) STORED,
  CHECK ((details & 15) = 0 OR content > 0),                  -- details of content only if content > 0
  CHECK ((details & 16) = 0 OR polish > 0),                   -- translation only if polish > 0
  CHECK (own_view OR idea + research + content + polish > 0)  -- made without AI always speaks for me
);

-- 3. Compact: the whole statement in 14 bits of one small integer (2 bytes):
--    value = idea<<12 | research<<10 | content<<8 | polish<<6 | details<<1 | own_view
--    e.g. v1-a0333-d1-m0 = 0<<12 | 3<<10 | 3<<8 | 3<<6 | 1<<1 | 0 = 4034.
--    The code is computed on reading (VIRTUAL, PostgreSQL 18+; before 18 write STORED).
CREATE TABLE machart_compact (
  machart smallint NOT NULL CHECK (machart BETWEEN 0 AND 16383),
  code text GENERATED ALWAYS AS ('v1-a' || ((machart >> 12) & 3)::text || ((machart >> 10) & 3)::text
    || ((machart >> 8) & 3)::text || ((machart >> 6) & 3)::text
    || '-d' || to_hex(((machart >> 1) & 31)::int) || '-m' || (machart & 1)::text) VIRTUAL,
  CHECK (((machart >> 1) & 15) = 0 OR ((machart >> 8) & 3) > 0),  -- details of content only if content > 0
  CHECK (((machart >> 5) & 1) = 0 OR ((machart >> 6) & 3) > 0),   -- translation only if polish > 0
  CHECK ((machart & 1) = 1 OR (machart >> 6) > 0)                 -- made without AI always speaks for me
);
