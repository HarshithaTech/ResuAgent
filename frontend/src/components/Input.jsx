import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function Input({ className = '', label, id, error, hint, ...props }) {
    return (
        <div className="w-full text-left space-y-1.5">
            {label && (
                <label htmlFor={id} className="block text-xs font-bold text-[#282B29] tracking-wider uppercase font-inter">
                    {label}
                </label>
            )}
            <input
                id={id}
                className={twMerge(clsx(
                    `w-full px-4 py-2.5 rounded-xl border border-[#E8E5DE] 
                    bg-white text-[#282B29] text-sm
                    placeholder:text-[#9E9D95] placeholder:font-normal
                    focus:outline-none focus:border-[#263D35] focus:ring-2 focus:ring-[#263D35]/10
                    transition-all duration-150`,
                    error && "border-[#9E3B3B] focus:border-[#9E3B3B] focus:ring-[#9E3B3B]/10",
                    className
                ))}
                {...props}
            />
            {hint && <p className="text-xs text-[#77766F]">{hint}</p>}
            {error && <p className="text-xs text-[#9E3B3B]">{error}</p>}
        </div>
    );
}
