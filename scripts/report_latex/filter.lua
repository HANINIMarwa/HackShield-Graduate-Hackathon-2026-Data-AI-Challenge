-- Pandoc filter of the PDF report: breakable inline code, table column widths from the content, absolute links.
local REPO = "https://github.com/HANINIMarwa/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/blob/BRANCH_Copy-Paste-FC/"
local ESC = { ["\\"]="\\textbackslash{}", ["{"]="\\{", ["}"]="\\}", ["$"]="\\$", ["&"]="\\&", ["#"]="\\#", ["%"]="\\%", ["_"]="\\_",
              ["^"]="\\textasciicircum{}", ["~"]="\\textasciitilde{}" }
local LINE = 112   -- characters of table text that fit on one line of the page

function Code(el)
  local out = el.text:gsub("[\\{}$&#%%_^~]", ESC)
  if utf8.len(el.text) <= 14 then return pandoc.RawInline("latex", "\\code{\\mbox{" .. out .. "}}") end   -- short ids stay whole
  out = out:gsub("([/.:,=])", "%1\\allowbreak{}"):gsub("(\\_)", "%1\\allowbreak{}"):gsub("(%w)%-(%w)", "%1-\\allowbreak{}%2")
  return pandoc.RawInline("latex", "\\code{" .. out .. "}")
end

function Link(el)
  if not el.target:match("^%a+:") and not el.target:match("^#") then el.target = REPO .. "docs/report/" .. el.target end
  return el
end

-- longest text and longest unbreakable piece of a cell, in characters (code is wider and breaks at its separators)
local function measure(blocks, bold)
  local len, word, cur = 0, 0, 0
  local function add(text, k, breaks)
    for ch in text:gmatch(utf8.charpattern) do
      len = len + k; cur = cur + k; if cur > word then word = cur end
      if ch:match(breaks) then cur = 0 end
    end
  end
  blocks:walk({ traverse = "topdown",
    Str = function(s) add(s.text, bold and 1.12 or 1, "[/]") end,
    Code = function(c) add(c.text, 1.16, "[-/.:,=_ ]") end,
    Space = function() len = len + 1; cur = 0 end, SoftBreak = function() len = len + 1; cur = 0 end })
  return len, word
end

local function widths(tbl)
  local n, want, need = #tbl.colspecs, {}, {}
  for c = 1, n do want[c], need[c] = 3, 3 end
  local function row(r, bold)
    for c, cell in ipairs(r.cells) do
      local l, w = measure(cell.contents, bold)
      want[c] = math.max(want[c], math.min(l + 1, 70)); need[c] = math.max(need[c], math.min(w + 1.5, 34))
    end
  end
  for _, r in ipairs(tbl.head.rows) do row(r, true) end
  for _, b in ipairs(tbl.bodies) do for _, r in ipairs(b.body) do row(r, false) end end
  local tw, tn = 0, 0
  for c = 1, n do want[c] = math.max(want[c], need[c]); tw = tw + want[c]; tn = tn + need[c] end
  local line = LINE - 2.2 * n
  for c = 1, n do
    local w
    if tw <= line then w = want[c] elseif tn >= line then w = need[c] * line / tn
    else w = need[c] + (line - tn) * (want[c] - need[c]) / (tw - tn) end
    tbl.colspecs[c] = { pandoc.AlignLeft, w / line }
  end
  -- estimated height in lines: the tallest cell of every row
  local lines = 4
  local function height(r)
    local most = 1
    for c, cell in ipairs(r.cells) do most = math.max(most, math.ceil(1.12 * measure(cell.contents) / (tbl.colspecs[c][2] * line))) end
    lines = lines + most
  end
  for _, r in ipairs(tbl.head.rows) do height(r) end
  for _, b in ipairs(tbl.bodies) do for _, r in ipairs(b.body) do height(r) end end
  return tbl, lines
end

-- every table: no empty header row, bold header, and enough room on the page for it together with the heading above it
local function blocks(list)
  local out = pandoc.List()
  for _, b in ipairs(list) do
    if b.t == "Table" then
      if pandoc.utils.stringify(b.head) == "" then b.head.rows = {} end
      local tbl, lines = widths(b)
      for _, r in ipairs(tbl.head.rows) do
        for _, cell in ipairs(r.cells) do
          cell.contents = cell.contents:walk({ Plain = function(p) return pandoc.Plain({ pandoc.Strong(p.content) }) end })
        end
      end
      local room, at = (lines <= 24 and lines or 12), #out + 1
      if at > 1 and out[at - 1].t == "Para" then at = at - 1; room = room + 2 + math.ceil(#pandoc.utils.stringify(out[at]) / 105) end
      if at > 1 and out[at - 1].t == "Header" then at = at - 1; room = room + 3 end
      out:insert(at, pandoc.RawBlock("latex", "\\Needspace{" .. room .. "\\baselineskip}"))
      out:insert(tbl)
    else
      if b.t == "BlockQuote" then   -- a note stays in one piece, under its heading
        local room, at = 2 + math.ceil(#pandoc.utils.stringify(b) / 95), #out + 1
        if at > 1 and out[at - 1].t == "Header" then at = at - 1; room = room + 4 end
        out:insert(at, pandoc.RawBlock("latex", "\\Needspace{" .. room .. "\\baselineskip}"))
      end
      out:insert(b)
    end
  end
  return out
end

-- widths are measured before the code is turned into LaTeX
return { { Pandoc = function(doc) doc.blocks = blocks(doc.blocks); return doc end }, { Code = Code, Link = Link } }
