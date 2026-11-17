import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function Card({ className, title, subtitle, action, children }) {
    return (
        <div className={twMerge(clsx("bg-white border border-[#E8E5DE] rounded-2xl shadow-subtle p-6 transition-all duration-200", className))}>
            {(title || subtitle || action) && (
                <div className="flex items-start justify-between mb-5 pb-4 border-b border-[#F0ECE4]">
                    <div>
                        {title && <h3 className="text-lg font-bold text-[#282B29] tracking-tight">{title}</h3>}
                        {subtitle && <p className="text-xs text-[#77766F] mt-0.5">{subtitle}</p>}
                    </div>
                    {action && <div>{action}</div>}
                </div>
            )}
            {children}
        </div>
    );
}
