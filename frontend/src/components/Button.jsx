import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function Button({ className, variant = 'primary', size = 'md', ...props }) {
    const baseStyles = "inline-flex items-center justify-center font-semibold rounded-xl transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-[#263D35]/20 focus:ring-offset-2 focus:ring-offset-[#F7F6F2] disabled:opacity-50 disabled:cursor-not-allowed select-none active:scale-[0.99]";
    
    const sizes = {
        sm: "px-3.5 py-1.5 text-xs",
        md: "px-5 py-2.5 text-sm",
        lg: "px-7 py-3.5 text-base",
    };

    const variants = {
        primary: "bg-[#263D35] text-white hover:bg-[#1B2C26] shadow-sm hover:shadow transition-colors",
        secondary: "bg-[#DCE7DD] text-[#263D35] hover:bg-[#CFDDCF] transition-colors",
        sand: "bg-[#E9E3D9] text-[#282B29] hover:bg-[#DFD8CC] transition-colors",
        terracotta: "bg-[#C47D55] text-white hover:bg-[#B56F48] shadow-sm transition-colors",
        outline: "bg-white text-[#282B29] border border-[#E8E5DE] hover:bg-[#F7F6F2] hover:border-[#D3CFBF] shadow-subtle transition-all",
        ghost: "bg-transparent text-[#77766F] hover:text-[#282B29] hover:bg-[#EFECE6] transition-colors",
    };

    return (
        <button
            className={twMerge(clsx(baseStyles, sizes[size], variants[variant], className))}
            {...props}
        />
    );
}
