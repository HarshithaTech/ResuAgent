import React from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { Button } from './Button';
import { Compass, Trophy, BarChart3, Sparkles, ArrowRight } from 'lucide-react';

export function Layout() {
    const location = useLocation();
    const isActive = (path) => location.pathname === path;

    return (
        <div className="min-h-screen flex flex-col bg-[#F7F6F2] text-[#282B29]">
            {/* Top Navigation */}
            <nav className="bg-[#F7F6F2]/90 backdrop-blur-md border-b border-[#E8E5DE] sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex justify-between items-center h-16 sm:h-20">
                        {/* Brand & Main Links */}
                        <div className="flex items-center gap-8">
                            <Link to="/" className="flex items-center gap-2 group">
                                <span className="font-serif text-2xl font-bold tracking-tight text-[#263D35] group-hover:text-[#1B2C26] transition-colors">
                                    ResuAgent<span className="text-[#C47D55]">.</span>
                                </span>
                                <span className="hidden sm:inline-block text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-[#DCE7DD] text-[#263D35]">
                                    Career AI
                                </span>
                            </Link>

                            <div className="hidden md:flex items-center gap-1">
                                <Link to="/">
                                    <button 
                                        className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-all ${
                                            isActive('/') 
                                                ? 'bg-[#E9E3D9] text-[#263D35] font-semibold' 
                                                : 'text-[#77766F] hover:text-[#282B29] hover:bg-[#EFECE6]'
                                        }`}
                                    >
                                        Home
                                    </button>
                                </Link>
                                <Link to="/dashboard">
                                    <button 
                                        className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-all flex items-center gap-1.5 ${
                                            isActive('/dashboard') 
                                                ? 'bg-[#E9E3D9] text-[#263D35] font-semibold' 
                                                : 'text-[#77766F] hover:text-[#282B29] hover:bg-[#EFECE6]'
                                        }`}
                                    >
                                        <Compass size={15} /> Career Hub
                                    </button>
                                </Link>
                                <Link to="/leaderboard">
                                    <button 
                                        className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-all flex items-center gap-1.5 ${
                                            isActive('/leaderboard') 
                                                ? 'bg-[#E9E3D9] text-[#263D35] font-semibold' 
                                                : 'text-[#77766F] hover:text-[#282B29] hover:bg-[#EFECE6]'
                                        }`}
                                    >
                                        <Trophy size={15} /> Leaderboard
                                    </button>
                                </Link>
                                <Link to="/admin">
                                    <button 
                                        className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-all flex items-center gap-1.5 ${
                                            isActive('/admin') 
                                                ? 'bg-[#E9E3D9] text-[#263D35] font-semibold' 
                                                : 'text-[#77766F] hover:text-[#282B29] hover:bg-[#EFECE6]'
                                        }`}
                                    >
                                        <BarChart3 size={15} /> Intelligence Console
                                    </button>
                                </Link>
                            </div>
                        </div>

                        {/* Direct CTA */}
                        <div className="flex items-center gap-3">
                            <Link to="/dashboard">
                                <Button size="sm" className="hidden sm:inline-flex items-center gap-1.5 bg-[#263D35] text-white hover:bg-[#1B2C26]">
                                    <Sparkles size={14} className="text-[#DCE7DD]" /> Create Roadmap
                                </Button>
                            </Link>
                        </div>
                    </div>
                </div>

                {/* Mobile Sub-Nav */}
                <div className="md:hidden flex items-center justify-around py-2 border-t border-[#E8E5DE] bg-[#F7F6F2] text-xs">
                    <Link to="/" className={`px-2 py-1 ${isActive('/') ? 'text-[#263D35] font-bold' : 'text-[#77766F]'}`}>Home</Link>
                    <Link to="/dashboard" className={`px-2 py-1 ${isActive('/dashboard') ? 'text-[#263D35] font-bold' : 'text-[#77766F]'}`}>Career Hub</Link>
                    <Link to="/leaderboard" className={`px-2 py-1 ${isActive('/leaderboard') ? 'text-[#263D35] font-bold' : 'text-[#77766F]'}`}>Leaderboard</Link>
                    <Link to="/admin" className={`px-2 py-1 ${isActive('/admin') ? 'text-[#263D35] font-bold' : 'text-[#77766F]'}`}>Console</Link>
                </div>
            </nav>

            {/* Main Content */}
            <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 sm:py-12">
                <Outlet />
            </main>

            {/* Editorial Minimal Footer */}
            <footer className="border-t border-[#E8E5DE] bg-[#F7F6F2] mt-auto">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#77766F]">
                    <div className="flex items-center gap-2">
                        <span className="font-serif font-bold text-[#263D35] text-sm">ResuAgent.</span>
                        <span>— Intentional career guidance & ATS gap analysis.</span>
                    </div>
                    <div className="flex items-center gap-6">
                        <span>Powered by Groq High-Speed AI</span>
                        <span>•</span>
                        <span>Deterministic ATS Scoring</span>
                        <span>•</span>
                        <Link to="/dashboard" className="text-[#263D35] hover:underline font-semibold flex items-center gap-1">
                            Launch Hub <ArrowRight size={12} />
                        </Link>
                    </div>
                </div>
            </footer>
        </div>
    );
}
