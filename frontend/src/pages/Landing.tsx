import { Link } from "react-router-dom";
const W = [["Technical skills", 40], ["Experience", 20], ["Projects", 15], ["Education", 10], ["Tools and domain", 10], ["Soft skills", 5]] as const;
export default function Landing() {
  return (<div className="hero"><h1>Know exactly how far your resume is from the job.</h1>
    <p>Upload your resume, paste a job description, and see every skill matched or missing with the line from your resume that proves it. Then practise the interview for the gaps.</p>
    <Link to="/login"><button className="btn">Analyze my resume</button></Link>
    <div className="ruler" role="img" aria-label="Score weights">{W.map(([n, w]) => <span key={n} style={{ width: w + "%" }}>{w}</span>)}</div>
    <div className="ruler-cap">Every score is built from these fixed weights: {W.map(([n, w]) => `${n} ${w}`).join(", ")}. It measures fit to one job description, not your chance of being hired.</div></div>);
}
