export default function Card({ title, subtitle, right, children }) {
  return (
    <div className="card">
      {(title || right) && (
        <div style={{display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:10}}>
          <div>
            {title && <h3 className="h">{title}</h3>}
            {subtitle && <div className="muted">{subtitle}</div>}
          </div>
          <div>{right}</div>
        </div>
      )}
      {children}
    </div>
  )
}
