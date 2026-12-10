import { formatCurrency } from "../utils/formatCurrency";

export default function ChartBar({ data, max }) {
  return (
    <div className="bar-group">
      <div className="bar income-bar" style={{ height: `${(data.income / max) * 150}px` }} title={`Income: ${formatCurrency(data.income)}`} />
      <div className="bar expenses-bar" style={{ height: `${(data.expenses / max) * 150}px` }} title={`Expenses: ${formatCurrency(data.expenses)}`} />
      <span>{data.label}</span>
    </div>
  );
}