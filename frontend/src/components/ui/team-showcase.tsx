import { useState } from 'react';
import { FaLinkedinIn, FaTwitter, FaBehance, FaInstagram } from 'react-icons/fa';
import { cn } from '../../lib/utils';

export interface TeamMember {
  id: string;
  name: string;
  role: string;
  image: string;
  social?: {
    twitter?: string;
    linkedin?: string;
    instagram?: string;
    behance?: string;
  };
}

const DEFAULT_MEMBERS: TeamMember[] = [
  {
    id: '1',
    name: 'Sai Bhargava',
    role: 'SYSTEM ADMINISTRATOR',
    image: '/sai_bhargava.jpeg',
    social: { twitter: '#', linkedin: '#' },
  },
  {
    id: '2',
    name: 'Sri Raj',
    role: 'AI ENGINEER',
    image: '/sri_raj.jpeg',
    social: { twitter: '#', linkedin: '#' },
  },
  {
    id: '3',
    name: 'Revanth',
    role: 'HARDWARE SPECIALIST',
    image: '/revanth.jpeg',
    social: { twitter: '#', linkedin: '#' },
  },
  {
    id: '4',
    name: 'Amar',
    role: 'SECURITY ANALYST',
    image: '/amar.jpeg',
    social: { linkedin: '#' },
  }
];

interface TeamShowcaseProps {
  members?: TeamMember[];
}

export default function TeamShowcase({ members = DEFAULT_MEMBERS }: TeamShowcaseProps) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  return (
    <div 
      className="w-full max-w-6xl mx-auto py-12 px-4 font-sans"
      style={{ display: 'flex', flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', alignItems: 'flex-start', gap: '3rem' }}
    >
      {members.map((member) => (
        <ProfileCard
          key={member.id}
          member={member}
          hoveredId={hoveredId}
          onHover={setHoveredId}
        />
      ))}
    </div>
  );
}

function ProfileCard({
  member,
  hoveredId,
  onHover,
}: {
  member: TeamMember;
  hoveredId: string | null;
  onHover: (id: string | null) => void;
}) {
  const isActive = hoveredId === member.id || hoveredId === null;

  return (
    <div
      className="flex flex-col items-center gap-4 cursor-pointer transition-transform duration-300 hover:-translate-y-2"
      onMouseEnter={() => onHover(member.id)}
      onMouseLeave={() => onHover(null)}
      style={{ width: '220px' }}
    >
      {/* Image Container */}
      <div
        style={{ width: '220px', height: '240px', flexShrink: 0, overflow: 'hidden', borderRadius: '16px', position: 'relative' }}
        className="shadow-lg border border-white/5"
      >
        <img
          src={member.image}
          alt={member.name}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            filter: isActive ? 'grayscale(0) brightness(1)' : 'grayscale(1) brightness(0.5)',
            transition: 'filter 0.4s ease',
          }}
        />
      </div>

      {/* Details */}
      <div className="flex flex-col items-center text-center">
        <h3 className="text-xl font-bold text-foreground tracking-tight">{member.name}</h3>
        <p className="text-xs font-semibold uppercase tracking-widest text-emerald-400 mt-1 mb-3">
          {member.role}
        </p>

        {/* Social Icons */}
        <div className="flex gap-3 text-muted-foreground">
          {member.social?.twitter && (
            <a href={member.social.twitter} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">
              <FaTwitter size={16} />
            </a>
          )}
          {member.social?.linkedin && (
            <a href={member.social.linkedin} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">
              <FaLinkedinIn size={16} />
            </a>
          )}
        </div>
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   Member name section
───────────────────────────────────────── */

function MemberRow({
  member,
  hoveredId,
  onHover,
}: {
  member: TeamMember;
  hoveredId: string | null;
  onHover: (id: string | null) => void;
}) {
  const isActive = hoveredId === member.id;
  const isDimmed = hoveredId !== null && !isActive;
  const hasSocial = member.social?.twitter ?? member.social?.linkedin ?? member.social?.instagram ?? member.social?.behance;

  return (
    <div
      className={cn(
        'cursor-pointer transition-opacity duration-300',
        isDimmed ? 'opacity-50' : 'opacity-100',
      )}
      onMouseEnter={() => onHover(member.id)}
      onMouseLeave={() => onHover(null)}
    >
      {/* Name + social*/}
      <div className="flex items-center gap-2.5">
        <span
          className={cn(
            'w-4 h-3 rounded-[5px] flex-shrink-0 transition-all duration-300',
            isActive ? 'bg-foreground w-5' : 'bg-foreground/25',
          )}
        />
        <span
          className={cn(
            'text-base md:text-[18px] font-semibold leading-none tracking-tight transition-colors duration-300',
            isActive ? 'text-foreground' : 'text-foreground/80',
          )}
        >
          {member.name}
        </span>

        {/* Social icons */}
        {hasSocial && (
          <div
            className={cn(
              'flex items-center gap-1.5 ml-0.5 transition-all duration-200',
              isActive
                ? 'opacity-100 translate-x-0'
                : 'opacity-0 -translate-x-2 pointer-events-none',
            )}
          >
            {member.social?.twitter && (
              <a
                href={member.social.twitter}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="p-1 rounded text-muted-foreground hover:text-foreground hover:bg-foreground/10 transition-all duration-150 hover:scale-110"
                title="X / Twitter"
              >
                <FaTwitter size={10} />
              </a>
            )}
            {member.social?.linkedin && (
              <a
                href={member.social.linkedin}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="p-1 rounded text-muted-foreground hover:text-foreground hover:bg-foreground/10 transition-all duration-150 hover:scale-110"
                title="LinkedIn"
              >
                <FaLinkedinIn size={10} />
              </a>
            )}
            {member.social?.instagram && (
              <a
                href={member.social.instagram}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="p-1 rounded text-muted-foreground hover:text-foreground hover:bg-foreground/10 transition-all duration-150 hover:scale-110"
                title="Instagram"
              >
                <FaInstagram size={10} />
              </a>
            )}
            {member.social?.behance && (
              <a
                href={member.social.behance}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="p-1 rounded text-muted-foreground hover:text-foreground hover:bg-foreground/10 transition-all duration-150 hover:scale-110"
                title="Behance"
              >
                <FaBehance size={10} />
              </a>
            )}
          </div>
        )}
      </div>

      {/* Role */}
      <p className="mt-1.5 pl-[27px] text-[7px] md:text-[10px] font-medium uppercase tracking-[0.2em] text-muted-foreground">
        {member.role}
      </p>
    </div>
  );
}
