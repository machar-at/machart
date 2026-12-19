-- Machart statement in SQLite 3.37+ (https://machar.at/spec.html)
-- CC BY 4.0, credit "Machart (machar.at)"

-- 1. Only the code. The CHECK tests the format; store codes as the generator and the API write them.
CREATE TABLE machart_code (
  machart TEXT NOT NULL CHECK (machart GLOB 'v1-a[0-3][0-3][0-3][0-3]-d[0-9a-f]-m[01]'
                            OR machart GLOB 'v1-a[0-3][0-3][0-3][0-3]-d1[0-9a-f]-m[01]')
) STRICT;

-- 2. Separate columns (to query, e.g. all texts with content 3); the code is computed.
CREATE TABLE machart_statement (
  idea     INTEGER NOT NULL CHECK (idea BETWEEN 0 AND 3),      -- 0 myself, 1 discussed with AI,
  research INTEGER NOT NULL CHECK (research BETWEEN 0 AND 3),  -- 2 together with AI, 3 by AI
  content  INTEGER NOT NULL CHECK (content BETWEEN 0 AND 3),
  polish   INTEGER NOT NULL CHECK (polish BETWEEN 0 AND 3),
  details  INTEGER NOT NULL DEFAULT 0 CHECK (details BETWEEN 0 AND 31),  -- 1 text, 2 images, 4 code, 8 audio, 16 translation
  own_view INTEGER NOT NULL CHECK (own_view IN (0, 1)),                  -- 1: speaks for me (m1)
  code TEXT GENERATED ALWAYS AS (printf('v1-a%d%d%d%d-d%x-m%d', idea, research, content, polish, details, own_view)) STORED,
  CHECK ((details & 15) = 0 OR content > 0),                      -- details of content only if content > 0
  CHECK ((details & 16) = 0 OR polish > 0),                       -- translation only if polish > 0
  CHECK (own_view = 1 OR idea + research + content + polish > 0)  -- made without AI always speaks for me
) STRICT;

-- 3. Compact: the whole statement in 14 bits of one small integer (2 bytes):
--    value = idea<<12 | research<<10 | content<<8 | polish<<6 | details<<1 | own_view
--    e.g. v1-a0333-d1-m0 = 0<<12 | 3<<10 | 3<<8 | 3<<6 | 1<<1 | 0 = 4034.
--    The code is computed on reading (VIRTUAL).
CREATE TABLE machart_compact (
  machart INTEGER NOT NULL CHECK (machart BETWEEN 0 AND 16383),
  code TEXT GENERATED ALWAYS AS (printf('v1-a%d%d%d%d-d%x-m%d', (machart >> 12) & 3, (machart >> 10) & 3,
    (machart >> 8) & 3, (machart >> 6) & 3, (machart >> 1) & 31, machart & 1)) VIRTUAL,
  CHECK (((machart >> 1) & 15) = 0 OR ((machart >> 8) & 3) > 0),  -- details of content only if content > 0
  CHECK (((machart >> 5) & 1) = 0 OR ((machart >> 6) & 3) > 0),   -- translation only if polish > 0
  CHECK ((machart & 1) = 1 OR (machart >> 6) > 0)                 -- made without AI always speaks for me
) STRICT;
