import Card from "./Card";
import QuickAccessItem from "./QuickAccessItem";
import { icons } from "../data/mockData";



export default function QuickAccess({ items }) {
  return (
    <Card title="Quick access">
      {items.map((item) => (
        <QuickAccessItem key={item} label={item} icon={icons[item]} />
      ))}
    </Card>
  );
}