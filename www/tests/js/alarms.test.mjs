// node --test tests/js/alarms.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { computeAlarms } from '../../resources/js/lib/alarms.js'
import { isOvertime } from '../../resources/js/lib/duration.js'

// Les sondes et la consigne arrivent sous forme de texte
const alarms = (T1, T2, target = '50') => computeAlarms({ T1, T2 }, target)

test('aucune alarme à la consigne', () => {
  assert.deepEqual(alarms('50.10', '49.80'), { T1: false, T2: false, toHigh: false, toLow: false, diff: false })
})

test('un bain froid ne déclenche pas l\'alarme haute', () => {
  assert.equal(alarms('9.00', '9.20').toHigh, false)
  assert.equal(alarms('9.00', '9.20').toLow, true)
})

test('l\'alarme haute suit chaque sonde', () => {
  assert.deepEqual([alarms('52.10', '50.00').T1, alarms('52.10', '50.00').T2], [true, false])
  assert.deepEqual([alarms('50.00', '52.10').T1, alarms('50.00', '52.10').T2], [false, true])
  assert.equal(alarms('99.80', '100.10').toHigh, true)
  assert.equal(alarms('52.00', '52.00').toHigh, false)
})

test('l\'écart entre sondes', () => {
  assert.equal(alarms('50.00', '50.10').diff, false)
  assert.equal(alarms('48.00', '51.00').diff, true)
  assert.equal(alarms('51.00', '48.00').diff, true)
})

test('valeurs illisibles : pas d\'alarme', () => {
  assert.deepEqual(alarms(undefined, 'x'), { T1: false, T2: false, toHigh: false, toLow: false, diff: false })
  assert.equal(computeAlarms({ T1: '80', T2: '80' }, null).toHigh, false)
})

test('dépassement de la durée du bain', () => {
  assert.equal(isOvertime(2700, '45'), false)
  assert.equal(isOvertime(2701, '45'), true)
  assert.equal(isOvertime(3601, '45'), true)
  assert.equal(isOvertime(1, '60'), false)
  assert.equal(isOvertime(3601, 60), true)
  assert.equal(isOvertime(10, null), false)
})
