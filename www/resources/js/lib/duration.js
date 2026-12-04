// Vrai lorsque le temps écoulé (en secondes) dépasse la durée du bain (en minutes).
export function isOvertime(elapsedSeconds, durationMinutes) {
  const duration = parseFloat(durationMinutes)

  return duration > 0 && elapsedSeconds > duration * 60
}
