// Окно входа и регистрации в стиле Windows 7
import { ReactNode } from "react";
import Icon from "./Icon";

interface Props {
  title: string;
  icon: string;
  children: ReactNode;
}

export default function AuthWindow({ title, icon, children }: Props) {
  return (
    <section className="aero-window">
      <div className="aero-titlebar">
        <Icon name={icon} size={16} />
        <span className="aero-title">{title}</span>
        <span className="aero-controls" aria-hidden="true">
          <span className="ctl">–</span>
          <span className="ctl">□</span>
          <span className="ctl close">×</span>
        </span>
      </div>
      <div className="aero-body">{children}</div>
    </section>
  );
}
