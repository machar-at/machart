-- Machart statement in MySQL 8.0.16+ and MariaDB 10.2+ (https://machar.at/spec.html)
-- CC BY 4.0, credit "Machart (machar.at)"
-- ascii_bin: the code is case-sensitive like everywhere else.

-- 1. Only the code. The CHECK tests the format; store codes as the generator and the API write them.
CREATE TABLE machart_code (
  machart VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  -- $ also matches before a final line break here: the last character must be the digit of m
  CHECK (machart REGEXP '^v1-a[0-3]{4}-d1?[0-9a-f]-m[01]$' AND RIGHT(machart, 1) IN ('0', '1'))
);

-- 2. Separate columns (to query, e.g. all texts with content 3); the code is computed.
CREATE TABLE machart_statement (
  idea     TINYINT UNSIGNED NOT NULL CHECK (idea <= 3),      -- 0 myself, 1 discussed with AI,
  research TINYINT UNSIGNED NOT NULL CHECK (research <= 3),  -- 2 together with AI, 3 by AI
  content  TINYINT UNSIGNED NOT NULL CHECK (content <= 3),
  polish   TINYINT UNSIGNED NOT NULL CHECK (polish <= 3),
  details  TINYINT UNSIGNED NOT NULL DEFAULT 0 CHECK (details <= 31),  -- 1 text, 2 images, 4 code, 8 audio, 16 translation
  own_view TINYINT UNSIGNED NOT NULL CHECK (own_view IN (0, 1)),       -- 1: speaks for me (m1)
  code VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin
    GENERATED ALWAYS AS (CONCAT('v1-a', idea, research, content, polish, '-d', LOWER(HEX(details)), '-m', own_view)) STORED,
  CHECK ((details & 15) = 0 OR content > 0),                      -- details of content only if content > 0
  CHECK ((details & 16) = 0 OR polish > 0),                       -- translation only if polish > 0
  CHECK (own_view = 1 OR idea + research + content + polish > 0)  -- made without AI always speaks for me
);

-- 3. Compact: the whole statement in 14 bits of one small integer (2 bytes):
--    value = idea<<12 | research<<10 | content<<8 | polish<<6 | details<<1 | own_view
--    e.g. v1-a0333-d1-m0 = 0<<12 | 3<<10 | 3<<8 | 3<<6 | 1<<1 | 0 = 4034.
--    The code is computed on reading (VIRTUAL).
CREATE TABLE machart_compact (
  machart SMALLINT UNSIGNED NOT NULL CHECK (machart <= 16383),
  code VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin
    GENERATED ALWAYS AS (CONCAT('v1-a', (machart >> 12) & 3, (machart >> 10) & 3, (machart >> 8) & 3, (machart >> 6) & 3,
      '-d', LOWER(HEX((machart >> 1) & 31)), '-m', machart & 1)) VIRTUAL,
  CHECK (((machart >> 1) & 15) = 0 OR ((machart >> 8) & 3) > 0),  -- details of content only if content > 0
  CHECK (((machart >> 5) & 1) = 0 OR ((machart >> 6) & 3) > 0),   -- translation only if polish > 0
  CHECK ((machart & 1) = 1 OR (machart >> 6) > 0)                 -- made without AI always speaks for me
);
