export function formatCurrency(amount) {
  const sign = amount < 0 ? "-" : "";
  return `${sign}€${Math.abs(amount).toLocaleString("de-DE")}`;
}
