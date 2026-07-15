"""Connector contract: every connector yields RawDoc dicts.

RawDoc = {
  "doc_id":  stable unique id, e.g. "github:owner/repo:readme"
  "title":   human title
  "source":  local | pdf | github | notion | slack
  "url":     link back to the original (or None)
  "updated": ISO date string of last modification (or None)
  "text":    full plain text content
  "department": optional pre-set department (skips LLM classification override)
}
"""
