import { ReactNode, useEffect, useMemo, useRef } from 'react';
import { createPortal } from 'react-dom';

type MenuPosition = {
  x: number;
  y: number;
};

export type ContextMenuItem = {
  label: string;
  shortcut?: string;
  icon?: ReactNode;
  onSelect: () => void;
};

type ContextMenuProps = {
  items: ContextMenuItem[];
  position: MenuPosition;
  onClose: () => void;
};

export const ContextMenu = ({ items, position, onClose }: ContextMenuProps): JSX.Element | null => {
  const menuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        onClose();
      }
    };

    const handlePointerDown = (event: MouseEvent | TouchEvent) => {
      if (!menuRef.current) {
        return;
      }
      if (!menuRef.current.contains(event.target as Node)) {
        onClose();
      }
    };

    const handleContextMenuOutside = (event: MouseEvent) => {
      if (!menuRef.current) {
        return;
      }
      if (!menuRef.current.contains(event.target as Node)) {
        onClose();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('touchstart', handlePointerDown);
    document.addEventListener('contextmenu', handleContextMenuOutside);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('touchstart', handlePointerDown);
      document.removeEventListener('contextmenu', handleContextMenuOutside);
    };
  }, [onClose]);

  useEffect(() => {
    const firstButton = menuRef.current?.querySelector<HTMLButtonElement>('button');
    firstButton?.focus();
  }, []);

  const style = useMemo(() => {
    if (typeof window === 'undefined') {
      return { top: position.y, left: position.x };
    }

    const OFFSET = 12;
    const MENU_WIDTH = 240;
    const MENU_HEIGHT = 160;
    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;

    const clampedLeft = Math.min(position.x, viewportWidth - MENU_WIDTH - OFFSET);
    const clampedTop = Math.min(position.y, viewportHeight - MENU_HEIGHT - OFFSET);

    return {
      top: Math.max(OFFSET, clampedTop),
      left: Math.max(OFFSET, clampedLeft),
    };
  }, [position]);

  if (typeof document === 'undefined') {
    return null;
  }

  return createPortal(
    <div className="fixed inset-0 z-50" role="presentation">
      <div
        ref={menuRef}
        className="absolute min-w-[220px] rounded-xl border border-slate-200 bg-white p-2 text-sm shadow-xl focus:outline-none dark:border-slate-700 dark:bg-slate-900"
        role="menu"
        tabIndex={-1}
        style={style}
      >
        <div className="flex items-center justify-between px-3 pb-2 text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">
          Actions
        </div>
        <div className="space-y-1">
          {items.map((item) => (
            <button
              key={item.label}
              type="button"
              role="menuitem"
              className="flex w-full items-center justify-between gap-4 rounded-lg px-3 py-2 text-left text-slate-700 transition hover:bg-slate-100 focus:bg-slate-100 focus:outline-none dark:text-slate-200 dark:hover:bg-slate-800 dark:focus:bg-slate-800"
              onClick={() => {
                item.onSelect();
                onClose();
              }}
            >
              <span className="flex items-center gap-3">
                {item.icon && <span className="text-slate-500 dark:text-slate-300">{item.icon}</span>}
                {item.label}
              </span>
              {item.shortcut && <span className="text-xs text-slate-400 dark:text-slate-500">{item.shortcut}</span>}
            </button>
          ))}
        </div>
      </div>
    </div>,
    document.body,
  );
};
