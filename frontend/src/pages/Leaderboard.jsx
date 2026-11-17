import React, { useState, useEffect } from 'react';
import { Card } from '../components/Card';
import api from '../api/axios';
import { Trophy, Medal, Award, Sparkles, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';

export function Leaderboard() {
    const [data, setData] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchLeaderboard();
    }, []);

    const fetchLeaderboard = async () => {
        try {
            const response = await api.get('/admin/dashboard');
            setData(response.data.leaderboard || []);
        } catch (error) {
            console.error("Failed to fetch leaderboard", error);
            // Default demo data
            setData([
                { name: "Harshitha K S", score: 94.5 },
                { name: "Alex Chen", score: 91.0 },
                { name: "Priya Sharma", score: 88.5 },
                { name: "David Miller", score: 84.0 },
                { name: "Sarah Jenkins", score: 79.5 }
            ]);
        } finally {
            setLoading(false);
        }
    };

    const getRankBadge = (index) => {
        switch (index) {
            case 0:
                return (
                    <div className="w-8 h-8 rounded-full bg-[#FAF1EC] border border-[#F0D8CC] text-[#C47D55] flex items-center justify-center font-bold text-xs">
                        <Trophy size={16} />
                    </div>
                );
            case 1:
                return (
                    <div className="w-8 h-8 rounded-full bg-[#EFF5F0] border border-[#DCE7DD] text-[#263D35] flex items-center justify-center font-bold text-xs">
                        <Medal size={16} />
                    </div>
                );
            case 2:
                return (
                    <div className="w-8 h-8 rounded-full bg-[#FAF9F5] border border-[#E8E5DE] text-[#77766F] flex items-center justify-center font-bold text-xs">
                        <Award size={16} />
                    </div>
                );
            default:
                return (
                    <div className="w-8 h-8 rounded-full bg-[#FAF9F5] border border-[#E8E5DE] text-[#77766F] flex items-center justify-center font-mono text-xs font-semibold">
                        #{index + 1}
                    </div>
                );
        }
    };

    return (
        <div className="max-w-4xl mx-auto space-y-8 animate-fade-in">
            {/* Header */}
            <div className="text-center max-w-xl mx-auto space-y-2 pb-2">
                <span className="text-xs font-bold uppercase tracking-wider text-[#C47D55] flex items-center justify-center gap-1.5">
                    <Sparkles size={14} /> Merit & Competency
                </span>
                <h1 className="font-serif text-3xl sm:text-4xl font-bold text-[#282B29]">
                    Student Leaderboard<span className="text-[#C47D55]">.</span>
                </h1>
                <p className="text-xs text-[#77766F]">
                    Recognizing candidates with the highest ATS alignment and verified roadmap completions.
                </p>
            </div>

            {/* List */}
            <div className="space-y-3">
                {data.map((student, idx) => (
                    <div 
                        key={idx}
                        className="bg-white border border-[#E8E5DE] rounded-2xl p-4 sm:p-5 shadow-subtle hover:shadow-card transition-all flex items-center justify-between gap-4"
                    >
                        <div className="flex items-center gap-4">
                            {getRankBadge(idx)}
                            <div>
                                <h4 className="text-sm font-bold text-[#282B29]">{student.name}</h4>
                                <span className="text-xs text-[#77766F]">Verified Candidate</span>
                            </div>
                        </div>

                        <div className="flex items-center gap-4">
                            <div className="text-right">
                                <span className="text-xs text-[#77766F] block">Resume Fit</span>
                                <span className="font-serif text-lg font-bold text-[#263D35]">
                                    {Math.round(student.score)}%
                                </span>
                            </div>
                            <div className="hidden sm:block w-24 bg-[#EFF5F0] rounded-full h-2 overflow-hidden border border-[#DCE7DD]">
                                <div 
                                    className="bg-[#263D35] h-full rounded-full transition-all duration-700"
                                    style={{ width: `${Math.min(student.score, 100)}%` }}
                                />
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            {/* Bottom Callout */}
            <div className="bg-[#FAF9F5] border border-[#E8E5DE] rounded-2xl p-6 text-center space-y-3">
                <h3 className="text-base font-bold text-[#282B29]">Want to see how your resume ranks?</h3>
                <p className="text-xs text-[#77766F] max-w-md mx-auto">
                    Upload your resume in the Career Hub to calculate your fit score and generate your 5-week improvement plan.
                </p>
                <div className="pt-1">
                    <Link to="/dashboard">
                        <button className="px-5 py-2 text-xs font-bold bg-[#263D35] text-white hover:bg-[#1B2C26] rounded-xl shadow-subtle transition-all">
                            Analyze My Resume Now
                        </button>
                    </Link>
                </div>
            </div>
        </div>
    );
}
