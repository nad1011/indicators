#ifndef AZ03_BINARY_IO_MQH
#define AZ03_BINARY_IO_MQH
// Canonical little-endian Windows MQL primitive bytes. Exact signed64/doubles
// and NULL/empty/UTF8 strings are retained. A 64MiB technical decode budget is
// not a strategy position limit. No files or authority are owned by this codec.
union AZBinaryLong { long value; uchar bytes[8]; };
union AZBinaryDouble { double value; uchar bytes[8]; };
class CAZBinaryIO
{
private:
   uchar m_bytes[]; int m_at; bool m_read,m_good;
   bool Transfer(uchar &bytes[],const int n)
   {
      if(!m_good || n<0 || n>67108864-m_at) { m_good=false; return false; }
      if(m_read)
      {
         if(n>ArraySize(m_bytes)-m_at || ArrayResize(bytes,n)!=n) { m_good=false; return false; }
         if(n>0) ArrayCopy(bytes,m_bytes,0,m_at,n);
      }
      else
      {
         if(ArrayResize(m_bytes,m_at+n,65536)!=m_at+n) { m_good=false; return false; }
         if(n>0) ArrayCopy(m_bytes,bytes,m_at,0,n);
      }
      m_at+=n; return true;
   }
public:
   CAZBinaryIO() { m_at=0; m_read=false; m_good=true; }
   void Decode(const uchar &bytes[])
   {
      m_at=0; m_read=true; m_good=ArraySize(bytes)<=67108864;
      if(!m_good || ArrayResize(m_bytes,ArraySize(bytes))!=ArraySize(bytes)) { m_good=false; return; }
      ArrayCopy(m_bytes,bytes);
   }
   void Encode() { ArrayResize(m_bytes,0); m_at=0; m_read=false; m_good=true; }
   bool Bytes(uchar &bytes[])
   {
      if(!m_good || ArrayResize(bytes,ArraySize(m_bytes))!=ArraySize(m_bytes)) { m_good=false; return false; }
      ArrayCopy(bytes,m_bytes); return true;
   }
   bool Good() { return m_good; }
   int Position() { return m_at; }
   bool Reading() { return m_read; }
   bool End() { return m_good && (!m_read || m_at==ArraySize(m_bytes)); }
   bool Long(long &value)
   {
      AZBinaryLong packed; packed.value=value; uchar bytes[]; ArrayResize(bytes,8);
      if(!m_read) for(int i=0;i<8;i++) bytes[i]=packed.bytes[i];
      if(!Transfer(bytes,8)) return false;
      if(m_read) { for(int i=0;i<8;i++) packed.bytes[i]=bytes[i]; value=packed.value; }
      return true;
   }
   bool Int(int &value)
   {
      AZBinaryLong packed; packed.value=value; uchar bytes[]; ArrayResize(bytes,4);
      if(!m_read) for(int i=0;i<4;i++) bytes[i]=packed.bytes[i];
      if(!Transfer(bytes,4)) return false;
      if(m_read) { long v=0; for(int i=0;i<4;i++) v|=((long)bytes[i])<<(8*i); value=(int)v; }
      return true;
   }
   bool Bool(bool &value)
   { int v=value ? 1 : 0; if(!Int(v) || v<0 || v>1) { m_good=false; return false; } if(m_read) value=v==1; return true; }
   bool Double(double &value)
   {
      AZBinaryDouble packed; packed.value=value; uchar bytes[]; ArrayResize(bytes,8);
      if(!m_read) for(int i=0;i<8;i++) bytes[i]=packed.bytes[i];
      if(!Transfer(bytes,8)) return false;
      if(m_read) { for(int i=0;i<8;i++) packed.bytes[i]=bytes[i]; value=packed.value; }
      if(!MathIsValidNumber(value)) { m_good=false; return false; } return true;
   }
   bool Length(int &value,const int minimum_width=1)
   {
      // Every encoded element consumes at least one byte. Guard before allocation.
      if(!Int(value) || value<0 || minimum_width<1 || value>67108864/minimum_width ||
         (m_read && value>(ArraySize(m_bytes)-m_at)/minimum_width))
      { m_good=false; return false; } return true;
   }
   bool Octets(uchar &value[],const int maximum)
   {
      int n=m_read ? 0 : ArraySize(value);
      if(maximum<0 || !Length(n) || n>maximum) { m_good=false; return false; }
      return Transfer(value,n);
   }
   bool Text(string &value)
   {
      uchar bytes[]; int n=0;
      if(!m_read && value==NULL) n=-1;
      else if(!m_read && StringLen(value)>0)
      { n=StringToCharArray(value,bytes,0,WHOLE_ARRAY,CP_UTF8)-1; if(n<0) { m_good=false; return false; } }
      if(!Int(n) || n< -1 || n>1048576) { m_good=false; return false; }
      if(n== -1) { if(m_read) value=NULL; return true; }
      if(!Transfer(bytes,n)) return false;
      if(m_read)
      {
         value=n==0 ? "" : CharArrayToString(bytes,0,n,CP_UTF8);
         if(n>0)
         {
            uchar check[]; int count=StringToCharArray(value,check,0,WHOLE_ARRAY,CP_UTF8)-1;
            if(count!=n) { m_good=false; return false; }
            for(int i=0;i<n;i++) if(check[i]!=bytes[i]) { m_good=false; return false; }
         }
      }
      return true;
   }
};
bool AZBinaryDigest(const uchar &bytes[],string &hex)
{
   // MQL CryptEncode rejects empty input; SHA256 still has a defined empty preimage.
   if(ArraySize(bytes)==0)
   { hex="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"; return true; }
   uchar key[],digest[]; if(CryptEncode(CRYPT_HASH_SHA256,bytes,key,digest)!=32) return false;
   hex=""; for(int i=0;i<32;i++) hex+=StringFormat("%02x",digest[i]); return true;
}
#endif
