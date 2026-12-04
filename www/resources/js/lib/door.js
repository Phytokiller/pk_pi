// Le démarrage automatique attend que le capot SE FERME. Un état « fermé »
// simplement rappelé par l'Ardbox (réponse à une demande de réglages, écran qui
// vient de s'ouvrir) ne doit pas lancer un bain.
export function hasJustClosed(before, now) {
  return before === false && now === true
}
