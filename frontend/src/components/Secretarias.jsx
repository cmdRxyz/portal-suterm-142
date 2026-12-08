import { useEffect, useState } from 'react';
import api from '../api';
import { AREAS_DEFAULT } from '../constants';

export default function Secretarias() {
  const [areas, setAreas] = useState(AREAS_DEFAULT);

  useEffect(() => {
    let active = true;
    api
      .get('/areas')
      .then(({ data }) => {
        if (active && Array.isArray(data) && data.length > 0) {
          setAreas(data);
        }
      })
      .catch(() => {
        // Conserva las 8 áreas base del prototipo
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <section id="secretarias" className="section active">
      <div className="panel">
        <h2>Directorio de las ocho áreas</h2>
        <div className="secretaries" id="secretaryList">
          {areas.map((a, i) => (
            <div className="secretary" key={a.id || i}>
              <h3>
                {i + 1}. {a.nombre}
              </h3>
              <p>{a.descripcion}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
