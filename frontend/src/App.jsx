import { useState, useEffect, useMemo } from 'react'
import axios from 'axios'
import {
  BarChart, Bar, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Label
} from 'recharts';
import './App.css'

function App() {
  const [users, setUsers] = useState([])
  const [selectedUser, setSelectedUser] = useState("")
  const [data, setData] = useState([]) 
  const [selectedDate, setSelectedDate] = useState(""); 
  const [dayDetails, setDayDetails] = useState(null); 

  const [currencyMode, setCurrencyMode] = useState('kWh'); 
  const PRICE_PER_KWH = 12.5; 

  const formatValue = (val) => {
    if (!val) return "0";
    if (currencyMode === 'RSD') return (val * PRICE_PER_KWH).toLocaleString('sr-RS', {maximumFractionDigits: 0});
    return val.toLocaleString('sr-RS', {maximumFractionDigits: 1});
  }

  const getUnit = () => currencyMode === 'RSD' ? ' RSD' : ' kWh';
  const formatDate = (dateStr) => {
    if (!dateStr || typeof dateStr !== 'string') return "";
    const parts = dateStr.split('-'); 
    if (parts.length >= 3) {
      return `${parts[2]}.${parts[1]}.${parts[0]}.`;
    }
    return dateStr;
  }

  const formatMonth = (monthStr) => {
    if (!monthStr || typeof monthStr !== 'string') return "";
    const parts = monthStr.split('-'); 
    if (parts.length >= 2) {
      return `${parts[1]}.${parts[0]}.`;
    }
    return monthStr;
  }

  useEffect(() => {
    axios.get('http://localhost:8000/users').then(res => {
      setUsers(res.data);
      if (res.data.length > 0) setSelectedUser(res.data[0]);
    })
  }, [])

  useEffect(() => {
    if (!selectedUser) return;
    axios.get(`http://localhost:8000/analysis/${selectedUser}?t=${Date.now()}`).then(res => {
      const cleanData = res.data.map(item => {
        let vamp = Number(item.vampire_kwh);
        let tot = Number(item.total_kwh);
        if (tot < vamp) tot = vamp;
        return {
          ...item,
          vampire_kwh: vamp,
          total_kwh: tot,
          useful_kwh: tot - vamp,
          month: item.date.substring(0, 7)
        };
      });
      setData(cleanData);
      if (cleanData.length > 0) setSelectedDate(cleanData[cleanData.length - 1].date);
    })
  }, [selectedUser])

  useEffect(() => {
    if (!selectedDate || !selectedUser) return;
    axios.get(`http://localhost:8000/details/${selectedUser}/${selectedDate}`).then(res => {
      setDayDetails(res.data);
    });
  }, [selectedDate, selectedUser]);

  const savingReports = useMemo(() => {
    const totalVampire = data.reduce((sum, d) => sum + d.vampire_kwh, 0);
    const avgMonthlyVampire = data.length > 0 ? (totalVampire / data.length) * 30 : 0;
    const projectedYearly = totalVampire * (365 / Math.max(data.length, 1));
    return {
      monthly: avgMonthlyVampire,
      yearly: projectedYearly,
      carbon: (projectedYearly * 0.8) / 1000 
    };
  }, [data]);

  const monthlyData = useMemo(() => {
    const grouped = {};
    data.forEach(d => {
      if (!grouped[d.month]) grouped[d.month] = { month: d.month, useful: 0, vampire: 0 };
      grouped[d.month].useful += d.useful_kwh;
      grouped[d.month].vampire += d.vampire_kwh;
    });
    return Object.values(grouped).sort((a, b) => a.month.localeCompare(b.month));
  }, [data]);

  const selectedDayStats = useMemo(() => data.find(d => d.date === selectedDate) || {}, [data, selectedDate]);

const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const isW = payload[0].unit === 'W';
      let title = "";

      if (isW) {
        title = `${formatDate(selectedDate)} u ${label}`;
      } else {
        title = label.includes('-') ? formatDate(label) : formatMonth(label);
      }
      
      return (
        <div style={{ background: 'rgba(20, 20, 20, 0.95)', border: '1px solid #444', padding: '10px', borderRadius: '8px', boxShadow: '0 4px 15px rgba(0,0,0,0.5)' }}>
          <p style={{ color: '#fff', margin: '0 0 8px 0', borderBottom: '1px solid #555', paddingBottom: '4px', fontWeight: 'bold' }}>
            📅 {title}
          </p>
          {payload.map((entry, index) => (
            <p key={index} style={{ color: entry.color, margin: '2px 0', fontSize: '0.9rem' }}>
              {entry.name}: <b>{isW ? entry.value.toFixed(0) : formatValue(entry.value)} {isW ? 'W' : getUnit()}</b>
            </p>
          ))}
        </div>
      );
    }
    return null;
  };

  return (
    <div className="dashboard">
      <div className="header">
        <div>
           <h1>⚡ NILM Infrastrukturni Sistem</h1>
           <p style={{color: '#666', margin: 0}}>Napredna AI detekcija i analiza "Vampirske" energije</p>
        </div>
        <div className="controls">
          <select value={selectedUser} onChange={(e) => setSelectedUser(e.target.value)}>
            {users.map(u => <option key={u} value={u}>{u}</option>)}
          </select>
          <button className="toggle-btn" onClick={() => setCurrencyMode(c => c === 'kWh' ? 'RSD' : 'kWh')}>
            {currencyMode === 'RSD' ? 'Prikaz: RSD' : 'Prikaz: kWh'}
          </button>
        </div>
      </div>

      {/* --- SEKCIJA 1: GLOBALNI IZVEŠTAJI O UŠTEDI --- */}
      <div className="stats-container" style={{ gridTemplateColumns: 'repeat(3, 1fr)', marginBottom: '20px' }}>
        <div className="card" style={{ borderTop: '5px solid #00e676' }}>
          <div className="subtext">💰 Projektovana Godišnja Ušteda</div>
          <div className="value" style={{ color: '#00e676' }}>{formatValue(savingReports.yearly)} {getUnit()}</div>
          <p className="card-info" style={{marginTop: '5px'}}>Iznos koji bespotrebno trošite na uređaje u stanju pripravnosti (standby).</p>
        </div>
        <div className="card" style={{ borderTop: '5px solid #2979ff' }}>
          <div className="subtext">📉 Mesečni Bilans Gubitaka</div>
          <div className="value" style={{ color: '#2979ff' }}>{formatValue(savingReports.monthly)} {getUnit()}</div>
          <p className="card-info" style={{marginTop: '5px'}}>Prosečna mesečna vrednost energije koju "vampirski" potrošači izvlače iz mreže.</p>
        </div>
        <div className="card" style={{ borderTop: '5px solid #FFBB28' }}>
          <div className="subtext">🌳 Redukcija CO2 Otiska</div>
          <div className="value" style={{ color: '#FFBB28' }}>{savingReports.carbon.toFixed(2)} Tona</div>
          <p className="card-info" style={{marginTop: '5px'}}>Godišnje smanjenje emisije štetnih gasova eliminacijom neefikasne potrošnje.</p>
        </div>
      </div>

      {/* --- SEKCIJA 2: MESEČNI GRAFIK --- */}
      <div className="chart-container">
        <div className="chart-header"><h3>📅 Mesečni udeo Vampirske Energije (Stacked)</h3></div>
        <div style={{ width: '100%', height: 300 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={monthlyData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#333" vertical={false} />
              <XAxis dataKey="month" stroke="#666" tickFormatter={formatMonth} />
              <YAxis stroke="#666" />
              <Tooltip content={<CustomTooltip />} />
              <Legend verticalAlign="top" height={36}/>
              <Bar dataKey="vampire" stackId="a" name="Vampirska Energija" fill="#ff4d4d" />
              <Bar dataKey="useful" stackId="a" name="Korisna Potrošnja" fill="#2979ff" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="chart-desc">
          Gornji grafik prikazuje odnos između energije iskorišćene za rad (plavo) i energije izgubljene u standby režimu (crveno). <strong>Cilj NILM sistema</strong> je minimizacija crvene zone.
        </p>
      </div>

      {/* --- SEKCIJA 3: DNEVNI INSPEKTOR I DETALJI --- */}
      <div className="stats-container" style={{ gridTemplateColumns: '1.2fr 1.2fr 1.6fr', marginTop: '20px', gap: '20px' }}>
        
        {/* KOLONA 1: DNEVNA STATISTIKA */}
        <div className="card">
            <h3>🔎 Dnevni Inspektor</h3>
            <input type="date" value={selectedDate} onChange={(e) => setSelectedDate(e.target.value)}
                   style={{ padding: '10px', background: '#333', color: 'white', border: '1px solid #555', borderRadius: '6px', width: '100%', marginBottom: '15px' }} />
            
            <div style={{ padding: '15px', background: '#222', borderRadius: '8px', borderLeft: '4px solid #ff4d4d', marginBottom: '10px' }}>
                <div className="subtext">Detektovan Standby (Base Load)</div>
                <div className="value" style={{ color: '#ff4d4d', fontSize: '1.4rem' }}>{selectedDayStats.standby_power_w || 0} W</div>
            </div>
            
            <div style={{ padding: '15px', background: '#222', borderRadius: '8px', borderLeft: '4px solid #00e676' }}>
                <div className="subtext">Gubitak za ovaj dan</div>
                <div className="value" style={{ color: '#00e676', fontSize: '1.4rem' }}>{formatValue(selectedDayStats.vampire_kwh)} {getUnit()}</div>
            </div>
            <p className="card-info" style={{marginTop: '15px'}}>
              AI algoritam je identifikovao ovaj nivo kao minimalnu kontinuiranu potrošnju koja ne prestaje ni tokom noćnih sati.
            </p>
        </div>

        {/* KOLONA 2: IDENTIFIKACIJA UREĐAJA */}
        <div className="card" style={{ background: '#1a1a1a', border: '1px solid #333' }}>
            <h3 style={{color: '#FFBB28'}}>⚠️ Detektovani "Fantomi"</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', fontSize: '0.82rem' }}>
                <div>
                    <strong>• Mrežna oprema (Ruter/Modem):</strong>
                    <p style={{margin: '2px 0', color: '#888'}}>Ovi uređaji troše 24/7. Iako je njihova snaga mala (10-20W), kumulativni trošak je visok.</p>
                </div>
                <div>
                    <strong>• Entertainment (TV/Konzole):</strong>
                    <p style={{margin: '2px 0', color: '#888'}}>U standby modu čekaju signal sa daljinskog ili vrše pozadinska ažuriranja softvera.</p>
                </div>
                <div>
                    <strong>• Kuhinjska elektronika:</strong>
                    <p style={{margin: '2px 0', color: '#888'}}>Digitalni satovi i senzori na rernama konstantno napajaju svoje ekrane.</p>
                </div>
                <div>
                    <strong>• Adapteri i Punjači:</strong>
                    <p style={{margin: '2px 0', color: '#888'}}>Napajanja ostavljena u utičnicama troše energiju čak i kada na njih nije priključen telefon ili laptop.</p>
                </div>
            </div>
        </div>

        {/* KOLONA 3: KRIVA OPTEREĆENJA (W) */}
        <div className="chart-container" style={{ margin: 0, padding: '15px' }}>
            <div className="chart-header"><h3>📈 Analiza Vremenske Serije (W)</h3></div>
            <div style={{ height: 250 }}>
                {dayDetails ? (
                    <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={dayDetails.chart_data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                            <XAxis dataKey="time" stroke="#666" minTickGap={40} />
                            <YAxis stroke="#666" />
                            <Tooltip content={<CustomTooltip />} />
                            <Legend verticalAlign="top" height={36}/>
                            <Area type="stepAfter" dataKey="power_w" unit="W" stroke="#2979ff" fill="#2979ff" fillOpacity={0.2} name="Ukupna Snaga" isAnimationActive={false} />
                            <Area type="stepAfter" dataKey="standby_w" unit="W" stroke="#ff4d4d" fill="none" strokeWidth={3} strokeDasharray="5 5" name="Standby Nivo" isAnimationActive={false} />
                        </AreaChart>
                    </ResponsiveContainer>
                ) : <p>Učitavanje...</p>}
            </div>
            <p className="chart-desc" style={{marginTop: '10px', fontSize: '0.75rem'}}>
              <strong>Isprekidana crvena linija</strong> predstavlja "pod" potrošnje detektovan od strane AI modela. Energija ispod ove linije je vaša "vampirska" energija.
            </p>
        </div>

      </div>
    </div>
  )
}
export default App