package com.ruoyi.system.mapper;

import com.github.jeffreyning.mybatisplus.base.MppBaseMapper;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.AnaPatientQueryList;
import com.ruoyi.system.domain.CheckItemStatistics;
import org.apache.ibatis.annotations.MapKey;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
public interface AnaPatientMapper extends MppBaseMapper<AnaPatient>
{
    /**
     * 查询患者信息
     * 
     * @param id 患者信息主键
     * @return 患者信息
     */
    public AnaPatient selectAnaPatientById(Long id);

    /**
     * 查询患者信息列表
     * 
     * @param anaPatient 患者信息
     * @return 患者信息集合
     */
    List<AnaPatient> selectAnaPatientList(AnaPatient anaPatient);


    List<AnaPatient> selectAnaPatientsList(AnaPatientQueryList anaPatientQueryList);
    List<AnaPatient> selectAnaPatientsListContrary(AnaPatientQueryList anaPatientQueryList);

    /**
     * 新增患者信息
     * 
     * @param anaPatient 患者信息
     * @return 结果
     */
    public int insertAnaPatient(AnaPatient anaPatient);

    /**
     * 修改患者信息
     * 
     * @param anaPatient 患者信息
     * @return 结果
     */
    public int updateAnaPatient(AnaPatient anaPatient);

    /**
     * 删除患者信息
     * 
     * @param id 患者信息主键
     * @return 结果
     */
    public int deleteAnaPatientById(Long id);

    /**
     * 批量删除患者信息
     * 
     * @param ids 需要删除的数据主键集合
     * @return 结果
     */
    public int deleteAnaPatientByIds(Long[] ids);


    @MapKey("annotation_state")
    public java.util.Map getStatistics();


    @MapKey("check_item")
    public CheckItemStatistics[] getCheckItemStatistics();

    boolean insertAnaPatientBatch(List<AnaPatient> anaPatientList);

    List<AnaPatient> selectAnaPatientListUnMarked(AnaPatient anaPatient);
}
