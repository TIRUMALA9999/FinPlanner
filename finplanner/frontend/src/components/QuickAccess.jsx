import Card from "./Card";
import QuickAccessItem from "./QuickAccessItem";

export default function QuickAccess({ items, title, icons }) {
  return (
    <Card title={title}>
      {items.map((item) => (
        <QuickAccessItem key={item} label={item} icon={icons[item]} />
      ))}
    </Card>
  );
}