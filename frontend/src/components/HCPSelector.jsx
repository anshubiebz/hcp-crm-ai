import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { fetchHCPs, setSelectedHcp } from '../store/hcpsSlice';

export default function HCPSelector() {
  const dispatch = useDispatch();
  const { list, selectedHcpId, status } = useSelector((s) => s.hcps);

  useEffect(() => {
    dispatch(fetchHCPs());
  }, [dispatch]);

  return (
    <div>
      <label htmlFor="hcp-select">Healthcare Professional</label>
      <select
        id="hcp-select"
        value={selectedHcpId || ''}
        onChange={(e) => dispatch(setSelectedHcp(Number(e.target.value)))}
      >
        {status === 'loading' && <option>Loading HCPs...</option>}
        {list.map((hcp) => (
          <option key={hcp.id} value={hcp.id}>
            {hcp.name} &middot; {hcp.specialty || 'General'}
          </option>
        ))}
      </select>
    </div>
  );
}
