import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000';

const client = axios.create({ baseURL: API_BASE });

export const getHCPs = () => client.get('/api/hcps/').then((r) => r.data);

export const getHCPInteractions = (hcpId) =>
  client.get(`/api/hcps/${hcpId}/interactions`).then((r) => r.data);

export const createInteraction = (payload) =>
  client.post('/api/interactions/', payload).then((r) => r.data);

export const updateInteraction = (id, payload) =>
  client.put(`/api/interactions/${id}`, payload).then((r) => r.data);

export const sendChatMessage = (payload) =>
  client.post('/api/chat/', payload).then((r) => r.data);

export const getTalkingPoints = (hcpId) =>
  client.get(`/api/interactions/hcp/${hcpId}/talking-points`).then((r) => r.data);

export const createFollowup = (interactionId, task, whenText) =>
  client
    .post(`/api/interactions/${interactionId}/followup`, null, {
      params: { task, when_text: whenText },
    })
    .then((r) => r.data);

export default client;
