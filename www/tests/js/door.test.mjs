// node --test tests/js/door.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { hasJustClosed } from '../../resources/js/lib/door.js'

test('seule la fermeture du capot démarre un bain', () => {
  assert.equal(hasJustClosed(false, true), true)
})

test('un état rappelé ou inconnu ne démarre rien', () => {
  for (const [before, now] of [[null, true], [true, true], [true, false], [false, false], [null, false], [true, null]]) {
    assert.equal(hasJustClosed(before, now), false, `${before} -> ${now}`)
  }
})
