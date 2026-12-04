// Calcul des alarmes de température d'un bain.
// Les sondes et la consigne arrivent sous forme de texte ("45.20", "50") :
// elles doivent être converties en nombres avant toute comparaison.

export const ALARM_LIMIT = 2 // écart toléré, en °C

export function computeAlarms(sensors, bathTemperature, limit = ALARM_LIMIT) {
  const t1 = parseFloat(sensors && sensors.T1)
  const t2 = parseFloat(sensors && sensors.T2)
  const target = parseFloat(bathTemperature)

  // Une valeur illisible (NaN) rend les comparaisons fausses : pas d'alarme.
  const T1 = t1 > target + limit
  const T2 = t2 > target + limit

  return {
    T1,
    T2,
    toHigh: T1 || T2,
    toLow: t1 < target - limit || t2 < target - limit,
    diff: Math.abs(t1 - t2) > limit,
  }
}
