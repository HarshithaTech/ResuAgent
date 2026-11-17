/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            fontFamily: {
                sans: ['Manrope', 'system-ui', '-apple-system', 'sans-serif'],
                serif: ['"DM Serif Display"', 'Georgia', 'serif'],
                mono: ['Inter', 'monospace'],
                inter: ['Inter', 'system-ui', 'sans-serif'],
            },
            colors: {
                // Editorial warm palette
                brand: {
                    primary: '#263D35',       // Deep Forest Green
                    dark: '#1B2C26',          // Deeper Forest Green
                    light: '#314E44',         // Muted Forest
                    sage: '#DCE7DD',          // Soft Sage Accent
                    sageLight: '#EFF5F0',     // Very soft sage surface
                    sand: '#E9E3D9',          // Warm Sand
                    sandLight: '#F3EFE9',     // Very pale sand
                    terracotta: '#C47D55',    // Terracotta Highlight
                    terracottaLight: '#FAF1EC',// Pale terracotta
                    terracottaDark: '#A8613A',
                },
                surface: {
                    bg: '#F7F6F2',            // Warm Ivory Background
                    card: '#FFFFFF',          // Crisp White Card
                    muted: '#FAFAF7',         // Subtle off-white
                    sand: '#E9E3D9',          // Warm Sand
                    border: '#E8E5DE',        // 1px Subtle Border
                    borderHover: '#D3CFBF',
                },
                ink: {
                    primary: '#282B29',       // Deep Charcoal text
                    muted: '#77766F',         // Muted gray-brown text
                    light: '#9E9D95',         // Light placeholder text
                },
                status: {
                    success: '#2D6A4F',
                    successBg: '#EFF7F2',
                    warning: '#A06B22',
                    warningBg: '#FDF7EB',
                    error: '#9E3B3B',
                    errorBg: '#FDF0F0',
                }
            },
            borderRadius: {
                'xl': '12px',
                '2xl': '16px',
                '3xl': '24px',
            },
            boxShadow: {
                'subtle': '0 1px 3px 0 rgba(40, 43, 41, 0.04), 0 1px 2px -1px rgba(40, 43, 41, 0.03)',
                'card': '0 2px 8px -2px rgba(40, 43, 41, 0.05), 0 1px 4px -1px rgba(40, 43, 41, 0.03)',
                'hover': '0 8px 24px -4px rgba(40, 43, 41, 0.08), 0 4px 12px -2px rgba(40, 43, 41, 0.04)',
            }
        },
    },
    plugins: [],
}
